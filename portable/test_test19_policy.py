import copy,json,tempfile,unittest
from pathlib import Path
from test19_candidate_policy import identity,expected_policy,canonical,sha,EXTRA,derive
from test_candidate_policy import CandidatePolicyTests
from candidate_policy import SUPPLEMENT
from package_portable import diagnostic_release_note

class Test19Gate(unittest.TestCase):
    def setUp(self):
        self.pin=json.loads((Path(__file__).parent/"test19-source.json").read_text())
        self.build=dict(self.pin,artifact_id=33,artifact_sha256="d"*64,artifact_bytes=12345)

    def test_exact_identity(self):
        identity(self.pin,self.build)
        for k,v in (("engine_run",12),("engine_commit","b"*40),("source_sha256","e"*64),
                    ("artifact_id",True),("artifact_sha256","x"*64),("artifact_bytes",0),
                    ("workflow_path","other.yml"),("artifact_name","other")):
            with self.subTest(k=k),self.assertRaises(ValueError):
                identity(self.pin,dict(self.build,**{k:v}))
        for k in ("artifact_id","artifact_sha256","artifact_bytes"):
            bad=dict(self.build);del bad[k]
            with self.assertRaises(ValueError):identity(self.pin,bad)

    def test_source_and_full_policy(self):
        helper=CandidatePolicyTests()
        helper.setUp()
        self.addCleanup(helper.doCleanups)
        candidate,historical,base,_,lock=helper.fixture()
        base["decision"]="Fixture policy."
        lock["engine"]={"commit":"c"*40}
        src={"schema":1,"state":"EXACT_STAGED_RESEARCH_SOURCE","project_commit":self.pin["engine_commit"],
             "engine_commit":lock["engine"]["commit"],"source_lock":lock,"historical_policy_sha256":sha(canonical(base)),
             "files":{f"src/{i}.cpp":{"sha256":"1"*64,"bytes":42} for i in range(34)},
             "physical_gpu":"NOT_RUN","release":False}
        pin=dict(self.pin,source_sha256=sha(canonical(src)))
        build=dict(self.build,source_sha256=pin["source_sha256"])
        patches=copy.deepcopy(base["patches"])
        patches[EXTRA]={"manifest_sha256":pin["source_sha256"],"project_commit":pin["engine_commit"],
          "engine_commit":lock["engine"]["commit"],"state":src["state"],"manifest":src,"kind":"cross-platform final source attestation"}
        reviewed=expected_policy(base,pin,lock,patches)
        for k,v in (("physical_gpu","PASS"),("release",True),("project_commit","f"*40)):
            bad=copy.deepcopy(patches);bad[EXTRA]["manifest"][k]=v
            with self.assertRaises(ValueError):expected_policy(base,pin,lock,bad)
        # Reconstruct a synthetic, internally consistent fixture through the real export gate.
        from export_engine_test import fingerprint
        def put(rel,obj):
            raw=json.dumps(obj).encode();(candidate/rel).write_bytes(raw)
            return {"sha256":sha(raw),"bytes":len(raw)}
        c=json.loads((candidate/"runtime-contract.json").read_bytes())
        c.update(project_commit=pin["engine_commit"],source_lock=lock)
        base["fingerprints"]["source_lock"]=fingerprint(lock)
        src["historical_policy_sha256"]=sha(canonical(base))
        pin["source_sha256"]=build["source_sha256"]=sha(canonical(src))
        patches[EXTRA]["manifest_sha256"]=pin["source_sha256"]
        reviewed=expected_policy(base,pin,lock,patches)
        e=json.loads((candidate/SUPPLEMENT).read_bytes())
        e.update(project_commit=pin["engine_commit"],source_lock=lock,delivery_policy=reviewed,reviewed_fingerprints=base["fingerprints"])
        m=json.loads((candidate/"delivery-manifest.json").read_bytes())
        m.update(project_commit=pin["engine_commit"],source_lock=lock,patches=patches,runtime_redistribution="BLOCKED")
        m["files"]["runtime-contract.json"]=put("runtime-contract.json",c)
        m["files"][SUPPLEMENT]=put(SUPPLEMENT,e)
        put("delivery-manifest.json",m)
        self.assertEqual(derive(candidate,historical,base,pin,build,lock)["test_id"],"Test19")
        e["delivery_policy"]["fingerprints"]["dependencies"]="0"*64
        m["files"][SUPPLEMENT]=put(SUPPLEMENT,e);put("delivery-manifest.json",m)
        with self.assertRaises(ValueError):derive(candidate,historical,base,pin,build,lock)

    def test_operator_note(self):
        note=diagnostic_release_note("Test19")
        self.assertIn("standardmaessig AUS",note)
        self.assertIn("Test18",note)
        self.assertIn("PathFix",note)
        self.assertNotIn("Test19",diagnostic_release_note("Test18"))

if __name__=="__main__":unittest.main()
