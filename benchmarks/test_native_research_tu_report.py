import copy,hashlib,unittest
from pathlib import Path
from native_research_build_report import load
from native_research_tu_report import validate

COMMIT="a628c87ac25a2cf5067c69f81930b9d27484f8a4"
P=Path(__file__).resolve().parent/"fixtures/gdn_alpha_dt_native_a628c87.json"
class NativeResearchObjectTests(unittest.TestCase):
    def test_actual_downloaded_dt_object_evidence(self):
        raw=P.read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(len(raw),990)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"dda1c81ac2a013f650c5083a9dad2a6c2c0f8398981d4248b2cac52657976dd0")
        r=validate(load(P),"gdn_alpha_dt",COMMIT)
        self.assertEqual(r["object_contract"],"PASS")
        for k in ("server_link","runtime_version","physical_gpu","model"):
            self.assertEqual(r[k],"NOT_RUN")
    def test_scope_and_mutations_fail_closed(self):
        r=load(P)
        for k,v in (("physical_gpu","PASS"),("portable_release",0),("schema",True),("scope","GDN_ALPHA_DT_RESEARCH_BUILD_ONLY"),
                    ("candidate_source_sha256","a"*64),("default","ON"),("candidate_object",r["original_object"]),
                    ("runtime_smoke","PASS"),("linked",{})):
            bad=copy.deepcopy(r);bad[k]=v
            with self.assertRaises(ValueError):validate(bad,"gdn_alpha_dt",COMMIT)
        for k,v in (("exit",False),("exit",1),("bytes",0),("sha256","bad")):
            bad=copy.deepcopy(r);bad["build_logs"]["candidate"][k]=v
            with self.assertRaises(ValueError):validate(bad,"gdn_alpha_dt",COMMIT)
        for kind,commit in (("hc_late_tail",COMMIT),("gdn_alpha_dt","b"*40)):
            with self.assertRaises(ValueError):validate(r,kind,commit)

    def test_actual_downloaded_hc_object_evidence(self):
        p=P.parent/"hc_late_tail_native_4f9aed9.json"
        raw=p.read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(len(raw),990)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"8f02b010cc18bfff35db52f9de62e989e2d86b8ec71d513819117b0f1cca5424")
        r=validate(load(p),"hc_late_tail","4f9aed9cdb4f6894d021dfe9fe1689f9fa8bc495")
        self.assertEqual(r["object_contract"],"PASS")
        self.assertEqual(r["server_link"],"NOT_RUN")
        self.assertEqual(r["physical_gpu"],"NOT_RUN")

    def test_actual_downloaded_hc_dependency_object_evidence(self):
        p=P.parent/"hc_late_tail_deps_native_13bbb6d.json"
        raw=p.read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(len(raw),995)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"b9af92d94cf38038a668ec4e511e1cd6b83b0c5651246b6932c3f02783ba8fe8")
        r=validate(load(p),"hc_late_tail_deps","13bbb6d0a93880d5c40230a18bcea5b68127a94f")
        self.assertEqual(r["object_contract"],"PASS")
        self.assertEqual(r["server_link"],"NOT_RUN")
        with self.assertRaises(ValueError):validate(load(p),"hc_late_tail","13bbb6d0a93880d5c40230a18bcea5b68127a94f")

    def test_actual_downloaded_fabric_alloc_object_evidence(self):
        p=P.parent/"fabric_alloc_native_1c286f8.json"
        raw=p.read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(len(raw),990)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"205d54f933a232a7c955a2d7790fd1e017dc55dd7abdb983ef5a33633adc6ab6")
        r=validate(load(p),"fabric_alloc","1c286f84f4401c5f7729ba122bdacc16f775fe81")
        self.assertEqual(r["object_contract"],"PASS")
        for k in ("server_link","runtime_version","physical_gpu","model"):
            self.assertEqual(r[k],"NOT_RUN")
        with self.assertRaises(ValueError):validate(load(p),"hc_late_tail","1c286f84f4401c5f7729ba122bdacc16f775fe81")
