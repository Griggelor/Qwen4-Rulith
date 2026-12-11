import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from candidate_policy import derive, extract_engine, EXPECTED, PAYLOAD, SUPPLEMENT, SCOPE
from export_engine_test import fingerprint


class CandidatePolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_exact_archive(self):
        zpath = self.root / "engine.zip"
        with zipfile.ZipFile(zpath, "w") as z:
            for n in EXPECTED:
                z.writestr(n, n.encode())
        with self.assertRaises(ValueError):
            extract_engine(zpath, "0" * 64, self.root / "bad")
        dest = self.root / "candidate"
        extract_engine(zpath, hashlib.sha256(zpath.read_bytes()).hexdigest(), dest)
        self.assertEqual({p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()}, EXPECTED)

    def test_archive_rejects_extra_path(self):
        zpath = self.root / "engine.zip"
        with zipfile.ZipFile(zpath, "w") as z:
            for n in EXPECTED | {"../bad.dll"}:
                z.writestr(n, b"x")
        with self.assertRaises(ValueError):
            extract_engine(zpath, hashlib.sha256(zpath.read_bytes()).hexdigest(), self.root / "bad")
        self.assertFalse((self.root / "bad").exists())

    def fixture(self):
        candidate = self.root / "engine"
        candidate.mkdir()
        def write(rel, data):
            p = candidate / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            return {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
        def obj(rel, value):
            return write(rel, json.dumps(value).encode())
        payload = {n: write(n, n.encode()) for n in PAYLOAD}
        commit = "a" * 40
        lock = {"toolchain": {"rocm_version": "test"}}
        c = {"schema": 1, "state": "ENGINE_CANDIDATE_LOCAL_ONLY", "project_commit":commit,
             "source_lock":lock, "payload":payload, "local_dependencies":{"dll":{"sha256":"1"*64}}, "external_imports":[]}
        fp = {k:fingerprint(v) for k,v in {"dependencies":c["local_dependencies"], "source_lock":lock,
              "sdk_packages":[], "sdk_notices":{}, "extra_notices":{}, "external_imports":[],
              "payload_notices":{k:v for k,v in payload.items() if k.startswith("licenses/")}}.items()}
        patches = {"patch.json":{"after_sha256":"b"*64,"spec_sha256":"c"*64}}
        reviewed = {"schema":1,"scope":SCOPE,"reviewed_artifact":22,
                    "fingerprints":fp,"patches":patches,"reference_notices":{}}
        evidence = {"state":"EVIDENCE_ONLY_NOT_LICENSE_CLEARANCE","project_commit":commit,
                    "source_lock":lock,"sdk_notice_candidates":{},"upstream_additional_notices":{},
                    "sdk_packages":[],"delivery_policy":reviewed,"reviewed_fingerprints":fp}
        files = dict(payload)
        files["runtime-contract.json"] = obj("runtime-contract.json",c)
        files[SUPPLEMENT] = obj(SUPPLEMENT,evidence)
        obj("delivery-manifest.json",{"schema":1,"scope":SCOPE,"project_commit":commit,
             "source_lock":lock,"reviewed_audit":22,"gpu_test":"NOT_RUN","patches":patches,"files":files})
        build = {"schema":1,"test_id":"Test03","engine_commit":commit,"engine_run":11,
                 "engine_branch":"test03-optimization","workflow_path":".github/workflows/windows-graph-trace.yml",
                 "artifact_name":"qwen4-rulith-engine-only-test"}
        return candidate, {"rocm_version":"test","artifact_id":99}, reviewed, build, lock

    def test_derive_and_keep_historical(self):
        args = self.fixture()
        p = derive(*args, 33, "d"*64)
        self.assertEqual(p["artifact_id"],33)
        self.assertEqual(p["test_id"],"Test03")
        self.assertEqual(args[1]["artifact_id"],99)

    def test_test04_policy_and_version_branch_guard(self):
        args = self.fixture()
        build = dict(args[3],test_id="Test04",engine_branch="test04-dflash2")
        p = derive(*args[:3],build,args[4],33,"d"*64)
        self.assertEqual(p["test_id"],"Test04")
        self.assertIn("Test04",p["scope"])
        for drift in ({"engine_branch":"test03-optimization"},{"test_id":"Test05"},
                      {"workflow_path":"other.yml"},{"artifact_name":"other"}):
            with self.subTest(drift=drift),self.assertRaises(ValueError):
                derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)

    def test_test05_requires_exact_pinned_artifact(self):
        args = self.fixture()
        build = dict(args[3], test_id="Test05", engine_branch="test05-qsa-dmtp",
                     artifact_id=33, artifact_sha256="d"*64)
        p = derive(*args[:3],build,args[4],33,"d"*64)
        self.assertEqual(p["test_id"],"Test05")
        self.assertEqual(p["artifact_sha256"],"d"*64)
        for drift in ({"engine_branch":"test04-dflash2"}, {"artifact_id":34},
                      {"artifact_sha256":"e"*64}, {"artifact_id":True}):
            with self.subTest(drift=drift),self.assertRaises(ValueError):
                derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)
        for key in ("artifact_id","artifact_sha256"):
            bad = dict(build)
            del bad[key]
            with self.subTest(missing=key),self.assertRaises(ValueError):
                derive(*args[:3],bad,args[4],33,"d"*64)
        for aid, digest in ((34,"d"*64),(33,"e"*64)):
            with self.assertRaises(ValueError):
                derive(*args[:3],build,args[4],aid,digest)

    def test_test06_exact_artifact_and_branch(self):
        args=self.fixture()
        build=dict(args[3],test_id="Test06",engine_branch="test06-ple",artifact_id=33,artifact_sha256="d"*64)
        self.assertEqual(derive(*args[:3],build,args[4],33,"d"*64)["test_id"],"Test06")
        for drift in ({"engine_branch":"test05-qsa-dmtp"},{"artifact_id":34},{"artifact_sha256":"e"*64}):
            with self.assertRaises(ValueError):
                derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)
        for key in ("artifact_id","artifact_sha256"):
            bad=dict(build);del bad[key]
            with self.assertRaises(ValueError):
                derive(*args[:3],bad,args[4],33,"d"*64)

    def test_test08_exact_artifact_and_branch(self):
        args=self.fixture()
        build=dict(args[3],test_id="Test08",engine_branch="test08-q8-narrow",artifact_id=33,artifact_sha256="d"*64)
        self.assertEqual(derive(*args[:3],build,args[4],33,"d"*64)["test_id"],"Test08")
        for drift in ({"engine_branch":"test06-ple"},{"artifact_id":34},{"artifact_sha256":"e"*64}):
            with self.assertRaises(ValueError):
                derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)
        for key in ("artifact_id","artifact_sha256"):
            bad=dict(build);del bad[key]
            with self.assertRaises(ValueError):
                derive(*args[:3],bad,args[4],33,"d"*64)

    def test_test09_exact_artifact_and_branch(self):
        args=self.fixture()
        build=dict(args[3],test_id="Test09",engine_branch="test09-ple-direct",artifact_id=33,artifact_sha256="d"*64)
        self.assertEqual(derive(*args[:3],build,args[4],33,"d"*64)["test_id"],"Test09")
        for drift in ({"engine_branch":"test08-q8-narrow"},{"artifact_id":34},{"artifact_sha256":"e"*64}):
            with self.assertRaises(ValueError):
                derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)
        for key in ("artifact_id","artifact_sha256"):
            bad=dict(build);del bad[key]
            with self.assertRaises(ValueError):
                derive(*args[:3],bad,args[4],33,"d"*64)

    def test_test10_exact_artifact_and_branch(self):
        args=self.fixture()
        build=dict(args[3],test_id="Test10",engine_branch="test10-auto-profile",artifact_id=33,artifact_sha256="d"*64)
        self.assertEqual(derive(*args[:3],build,args[4],33,"d"*64)["test_id"],"Test10")
        for drift in ({"engine_branch":"test09-ple-direct"},{"artifact_id":34},{"artifact_sha256":"e"*64}):
            with self.assertRaises(ValueError):
                derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)
        for key in ("artifact_id","artifact_sha256"):
            bad=dict(build);del bad[key]
            with self.assertRaises(ValueError):
                derive(*args[:3],bad,args[4],33,"d"*64)

    def test_test11_exact_artifact_and_branch(self):
        args=self.fixture()
        build=dict(args[3],test_id="Test11",engine_branch="test11-moe-compact",artifact_id=33,artifact_sha256="d"*64)
        self.assertEqual(derive(*args[:3],build,args[4],33,"d"*64)["test_id"],"Test11")
        for drift in ({"engine_branch":"test10-auto-profile"},{"artifact_id":34},{"artifact_sha256":"e"*64}):
            with self.assertRaises(ValueError):
                derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)
        for key in ("artifact_id","artifact_sha256"):
            bad=dict(build);del bad[key]
            with self.assertRaises(ValueError):
                derive(*args[:3],bad,args[4],33,"d"*64)

    def test_test12_exact_artifact_and_branch(self):
        args=self.fixture()
        build=dict(args[3],test_id="Test12",engine_branch="test12-decode-observability",artifact_id=33,artifact_sha256="d"*64)
        self.assertEqual(derive(*args[:3],build,args[4],33,"d"*64)["test_id"],"Test12")
        for drift in ({"engine_branch":"test11-moe-compact"},{"artifact_id":34},{"artifact_sha256":"e"*64}):
            with self.assertRaises(ValueError):
                derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)
        for key in ("artifact_id","artifact_sha256"):
            bad=dict(build);del bad[key]
            with self.assertRaises(ValueError):
                derive(*args[:3],bad,args[4],33,"d"*64)

    def test_test13_exact_artifact_and_branch(self):
        args=self.fixture()
        build=dict(args[3],test_id="Test13",engine_branch="test13-qsa-pair-decode",artifact_id=33,artifact_sha256="d"*64)
        self.assertEqual(derive(*args[:3],build,args[4],33,"d"*64)["test_id"],"Test13")
        for drift in ({"engine_branch":"test12-decode-observability"},{"artifact_id":34},{"artifact_sha256":"e"*64}):
            with self.assertRaises(ValueError):
                derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)
        for key in ("artifact_id","artifact_sha256"):
            bad=dict(build);del bad[key]
            with self.assertRaises(ValueError):
                derive(*args[:3],bad,args[4],33,"d"*64)

    def test_test14_exact_artifact_and_branch(self):
        args=self.fixture()
        build=dict(args[3],test_id="Test14",engine_branch="test14-integer-reuse",artifact_id=33,artifact_sha256="d"*64)
        self.assertEqual(derive(*args[:3],build,args[4],33,"d"*64)["test_id"],"Test14")
        for drift in ({"engine_branch":"test13-qsa-pair-decode"},{"artifact_id":34},{"artifact_sha256":"e"*64}):
            with self.assertRaises(ValueError):
                derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)
        for key in ("artifact_id","artifact_sha256"):
            bad=dict(build);del bad[key]
            with self.assertRaises(ValueError):
                derive(*args[:3],bad,args[4],33,"d"*64)

    def test_test15_exact_artifact_and_branch(self):
        args=self.fixture()
        build=dict(args[3],test_id="Test15",engine_branch="test15-lowbit-reuse",artifact_id=33,artifact_sha256="d"*64)
        self.assertEqual(derive(*args[:3],build,args[4],33,"d"*64)["test_id"],"Test15")
        for drift in ({"engine_branch":"test14-integer-reuse"},{"artifact_id":34},{"artifact_sha256":"e"*64}):
            with self.assertRaises(ValueError):
                derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)
        for key in ("artifact_id","artifact_sha256"):
            bad=dict(build);del bad[key]
            with self.assertRaises(ValueError):
                derive(*args[:3],bad,args[4],33,"d"*64)

    def test_current_exact_artifact_and_branch(self):
        args = self.fixture()
        for test_id in ("Test16", "Test17", "Test18"):
            with self.subTest(test_id=test_id):
                build=dict(args[3],test_id=test_id,engine_branch="test16-topk-ties",artifact_id=33,artifact_sha256="d"*64)
                self.assertEqual(derive(*args[:3],build,args[4],33,"d"*64)["test_id"],test_id)
                for drift in ({"engine_branch":"test15-lowbit-reuse"},{"artifact_id":34},{"artifact_sha256":"e"*64}):
                    with self.assertRaises(ValueError):
                        derive(*args[:3],dict(build,**drift),args[4],33,"d"*64)
                for key in ("artifact_id","artifact_sha256"):
                    bad=dict(build);del bad[key]
                    with self.assertRaises(ValueError):
                        derive(*args[:3],bad,args[4],33,"d"*64)

    def test_reject_wrong_commit_and_modified_file(self):
        args = self.fixture()
        wrong = dict(args[3],engine_commit="b"*40)
        with self.assertRaises(ValueError):
            derive(*args[:3],wrong,args[4],33,"d"*64)
        (args[0]/"bin/hip/llama-server.exe").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            derive(*args,33,"d"*64)


if __name__ == "__main__":
    unittest.main()
