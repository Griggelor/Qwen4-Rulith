import tempfile
import unittest
from pathlib import Path
from export_engine_test import fingerprint, git_blob, link_evidence, validate, SCOPE
from engine_candidate import PAYLOAD


class ExportTests(unittest.TestCase):
    def fixture(self):
        c = {"schema":1,"state":"ENGINE_CANDIDATE_LOCAL_ONLY","project_commit":"fixture",
             "source_lock":{},"payload":{p:{"sha256":"a"} for p in PAYLOAD},
             "local_dependencies":{"bin/hip/libomp140.x86_64.dll":{"sha256":"b"}},"external_imports":{}}
        e = {"state":"EVIDENCE_ONLY_NOT_LICENSE_CLEARANCE","project_commit":"fixture","source_lock":{},
             "sdk_packages":[{"name":"rocm","version":"fixture"}],
             "sdk_notice_candidates":{"notice":{"sha256":"s","state":"TEXT","text":"MIT"}},
             "upstream_additional_notices":{"notice":{"sha256":"n","text":"MIT"}}}
        patches = {"patch.json":{"after_sha256":"a","spec_sha256":"b"}}
        p = {"schema":1,"scope":SCOPE,"patches":patches.copy(),"reference_notices":{},
             "fingerprints":{"dependencies":fingerprint(c["local_dependencies"]),"source_lock":fingerprint({}),
                             "sdk_packages":fingerprint(e["sdk_packages"]),"sdk_notices":fingerprint({"notice":"s"}),
                             "extra_notices":fingerprint({"notice":"n"}),"external_imports":fingerprint({}),
                             "payload_notices":fingerprint({k:v for k,v in c["payload"].items() if k.startswith("licenses/")})}}
        return c,e,patches,p

    def test_exact_reviewed_evidence(self):
        c,e,patches,p = self.fixture()
        self.assertEqual(validate(c,e,patches,p),p["fingerprints"])

    def test_dependency_or_notice_drift_fails(self):
        c,e,patches,p = self.fixture()
        c["local_dependencies"]["extra.dll"] = {"sha256":"x"}
        with self.assertRaises(ValueError):
            validate(c,e,patches,p)
        c,e,patches,p = self.fixture()
        e["sdk_notice_candidates"]["notice"]["state"] = "NON_UTF8"
        with self.assertRaises(ValueError):
            validate(c,e,patches,p)

    def test_patch_drift_fails(self):
        c,e,patches,p = self.fixture()
        patches["patch.json"] = {"after_sha256":"changed"}
        with self.assertRaises(ValueError):
            validate(c,e,patches,p)

    def test_link_evidence_and_unreviewed_tls(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            file = p / "build.ninja"
            file.write_text('  LINK_LIBRARIES = "C:/some path/llama.lib" kernel32.lib\n',encoding="utf-8")
            self.assertEqual(link_evidence(p),["kernel32.lib","llama.lib"])
            file.write_text("  DEFINES = -DCPPHTTPLIB_OPENSSL_SUPPORT\n  LINK_LIBRARIES = libssl.lib\n",encoding="utf-8")
            with self.assertRaises(ValueError):
                link_evidence(p)

    def test_git_blob(self):
        self.assertEqual(git_blob(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")


if __name__ == "__main__":
    unittest.main()
