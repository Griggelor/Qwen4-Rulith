import copy
import tempfile
import unittest
from pathlib import Path
from native_research_build_report import PINS, RANK_BLOB, REFERENCE_INNER, OWN, LIMITATIONS, GDN_LIMITATIONS, GDN_DT_LIMITATIONS, DT_MODES, HC_LIMITATIONS, HC_MODES, validate, load

COMMIT="a"*40

def record(n, log=False):
    r={"bytes":1024,"sha256":str(n)*64}
    if log:r["exit"]=0
    return r

def fixture(kind):
    scope,original,candidate=PINS[kind]
    r=dict(schema=1,scope=scope,physical_gpu="NOT_RUN",model="NOT_RUN",portable_release=False,
           project_commit=COMMIT,original_source_sha256=original,candidate_source_sha256=candidate,
           default="OFF",build_logs={k:record(i,True) for i,k in enumerate(("original","candidate","link"),1)},
           original_object=record(4),candidate_object=record(5),linked_object=record(6),
           linked={"llama-server.exe":record(7),"ggml-hip.dll":record(8)})
    if kind=="rank":
        r.update(original_source_git_blob=RANK_BLOB,runtime_smoke="NOT_RUN")
    else:
        own={k:record(9) for k in OWN}
        own.update(copy.deepcopy(r["linked"]))
        r["runtime_smoke"]=dict(reference_id=16535602272,reference_inner_sha256=REFERENCE_INNER,
            own_binaries=own,pe_audit=dict(x64_pe_files=18,local_import_symbols_checked=500,
                system_imports=["kernel32.dll"],dynamic_loads="NOT_FULLY_TESTED"),
            version_smoke={k:dict(exit=0,version_marker=True) for k in (HC_MODES if kind=="hc_late_tail_deps" else DT_MODES if kind=="gdn_alpha_dt" else ("off","on"))},
            device_dispatch="NOT_RUN",limitations=list(HC_LIMITATIONS if kind=="hc_late_tail_deps" else GDN_DT_LIMITATIONS if kind=="gdn_alpha_dt" else GDN_LIMITATIONS if kind=="gdn_alpha" else LIMITATIONS))
    return r

class NativeResearchBuildTests(unittest.TestCase):
    def test_exact_complete_reports(self):
        for kind in PINS:
            r=fixture(kind)
            v=validate(r,kind,COMMIT)
            self.assertEqual(v["build_contract"],"PASS")
            self.assertEqual(v["physical_gpu"],"NOT_RUN")
            self.assertEqual(v["runtime_version"],"NOT_RUN" if kind=="rank" else "PASS")
            self.assertTrue(v["final_object_changed_from_first_candidate"])
            r["linked_object"]=copy.deepcopy(r["candidate_object"])
            self.assertFalse(validate(r,kind,COMMIT)["final_object_changed_from_first_candidate"])

    def test_wrong_kind_commit_scope_and_pin(self):
        for kind in PINS:
            r=fixture(kind)
            for k,v in (("schema",True),("project_commit","b"*40),("scope","PRODUCTION"),
                        ("physical_gpu","PASS"),("model","PASS"),("portable_release",0),
                        ("default","ON"),("candidate_source_sha256","b"*64),("original_source_sha256","c"*64)):
                with self.subTest(kind=kind,field=k):
                    bad=copy.deepcopy(r);bad[k]=v
                    with self.assertRaises(ValueError):validate(bad,kind,COMMIT)
            with self.assertRaises(ValueError):validate(r,kind,"c"*40)
        with self.assertRaises(ValueError):validate(fixture("rank"),"direct_scan",COMMIT)

    def test_incomplete_or_failed_link_and_unchanged_object(self):
        for kind in PINS:
            r=fixture(kind)
            for field in ("linked","linked_object","build_logs"):
                bad=copy.deepcopy(r);del bad[field]
                with self.assertRaises(ValueError):validate(bad,kind,COMMIT)
            for field in ("candidate_object","linked_object"):
                bad=copy.deepcopy(r);bad[field]=bad["original_object"]
                with self.assertRaises(ValueError):validate(bad,kind,COMMIT)
            for field,value in (("exit",1),("exit",False),("bytes",True),("bytes",0),("sha256","bad")):
                bad=copy.deepcopy(r);bad["build_logs"]["link"][field]=value
                with self.assertRaises(ValueError):validate(bad,kind,COMMIT)
            bad=copy.deepcopy(r);bad["linked"]["foreign.dll"]=record(1)
            with self.assertRaises(ValueError):validate(bad,kind,COMMIT)

    def test_runtime_contract_mutations(self):
        r=fixture("direct_scan")
        mutations=[
            lambda a:a.update(reference_id=1),
            lambda a:a.update(reference_inner_sha256="b"*64),
            lambda a:a.update(device_dispatch="PASS"),
            lambda a:a["own_binaries"].pop("ggml-hip.dll"),
            lambda a:a["own_binaries"].update({"ggml-hip.dll":record(1)}),
            lambda a:a["version_smoke"].pop("on"),
            lambda a:a["version_smoke"]["on"].update(version_marker=1),
            lambda a:a["version_smoke"]["off"].update(exit=False),
            lambda a:a["pe_audit"].update(dynamic_loads="PASS"),
            lambda a:a["pe_audit"].update(system_imports=["C:/private/foo.dll"]),
            lambda a:a["pe_audit"].update(x64_pe_files=2),
            lambda a:a["limitations"].clear(),
        ]
        for change in mutations:
            bad=copy.deepcopy(r);change(bad["runtime_smoke"])
            with self.assertRaises(ValueError):validate(bad,"direct_scan",COMMIT)
        rank=fixture("rank");rank["runtime_smoke"]=r["runtime_smoke"]
        with self.assertRaises(ValueError):validate(rank,"rank",COMMIT)

    def test_actual_downloaded_direct_scan_evidence(self):
        import hashlib
        p=Path(__file__).resolve().parent/"fixtures/direct_scan_native_8f03552.json"
        raw=p.read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(len(raw),4478)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "671ca39e8175fa2d7ce7c8ac52dbf2a0563149d1ec1af0b338105fab73c34bd4")
        r=load(p)
        result=validate(r,"direct_scan","8f035526f59b2bb7c48d826d934ab6576c1062b6")
        self.assertEqual(result["runtime_version"],"PASS")
        self.assertFalse(result["final_object_changed_from_first_candidate"])
        self.assertEqual(r["runtime_smoke"]["pe_audit"]["x64_pe_files"],22)
        self.assertEqual(r["runtime_smoke"]["pe_audit"]["local_import_symbols_checked"],4256)
        self.assertEqual(r["linked"]["ggml-hip.dll"]["sha256"],
                         "c369c4e9ec5c6ce19ce8f8b0ea76146c1df1516c26acd1117c9e1ae4c212a87c")

    def test_gdn_smoke_scope_separate_from_direct_scan(self):
        r=fixture("gdn_alpha")
        self.assertEqual(validate(r,"gdn_alpha",COMMIT)["runtime_version"],"PASS")
        for bad in (fixture("direct_scan")["runtime_smoke"],"NOT_RUN"):
            r["runtime_smoke"]=bad
            with self.assertRaises(ValueError):validate(r,"gdn_alpha",COMMIT)

    def test_actual_downloaded_rank_evidence(self):
        import hashlib
        p=Path(__file__).resolve().parent/"fixtures/qsa_rank_native_d3eddc8.json"
        raw=p.read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(len(raw),1666)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "09b2b88373abc1535b9604331c7089c4baeec2e06c3b86db483d9eb03e74cb2e")
        result=validate(load(p),"rank","d3eddc815f2d1a56942d1bfbb647fb4a69d3cb68")
        self.assertEqual(result["runtime_version"],"NOT_RUN")
        self.assertFalse(result["final_object_changed_from_first_candidate"])
        self.assertEqual(result["linked"]["ggml-hip.dll"]["sha256"],
                         "d5fbd6a9e0c659a1bb7429c6bcd81c337facda449cc3ba83aca75dd57bd123aa")

    def test_actual_downloaded_gdn_alpha_evidence(self):
        import hashlib
        root=Path(__file__).resolve().parent/"fixtures"
        p=root/"gdn_alpha_native_83330af.json"
        q=root/"gdn_alpha_validated_83330af.json"
        for path,size,digest in ((p,4482,"a1abaf8931cdd5b9c20bde7740c16942240fcc66b234ae8ceee6c335fed691b2"),
                                 (q,635,"8c6ea7abecf4ccce2071cfb52ea89bfb7a17d240515b1e73120a720178b83e24")):
            raw=path.read_bytes().replace(b"\r\n",b"\n")
            self.assertEqual(len(raw),size)
            self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
        r=load(p)
        self.assertEqual(validate(r,"gdn_alpha","83330afd7697caa89c58b06dc90d2ac87dad8275"),load(q))
        self.assertEqual(r["runtime_smoke"]["pe_audit"]["local_import_symbols_checked"],4258)
        self.assertEqual(r["runtime_smoke"]["pe_audit"]["x64_pe_files"],22)

    def test_dt_four_version_modes_and_separate_scope(self):
        r=fixture("gdn_alpha_dt")
        self.assertEqual(validate(r,"gdn_alpha_dt",COMMIT)["runtime_version"],"PASS")
        for mode in DT_MODES:
            bad=copy.deepcopy(r)
            bad["runtime_smoke"]["version_smoke"].pop(mode)
            with self.assertRaises(ValueError):validate(bad,"gdn_alpha_dt",COMMIT)
            bad=copy.deepcopy(r)
            bad["runtime_smoke"]["version_smoke"][mode]["exit"]=1
            with self.assertRaises(ValueError):validate(bad,"gdn_alpha_dt",COMMIT)
        for kind in ("gdn_alpha","direct_scan"):
            bad=copy.deepcopy(r)
            bad["runtime_smoke"]=fixture(kind)["runtime_smoke"]
            with self.assertRaises(ValueError):validate(bad,"gdn_alpha_dt",COMMIT)

    def test_hc_four_version_modes_and_separate_scope(self):
        r=fixture("hc_late_tail_deps")
        self.assertEqual(validate(r,"hc_late_tail_deps",COMMIT)["runtime_version"],"PASS")
        for mode in HC_MODES:
            bad=copy.deepcopy(r)
            bad["runtime_smoke"]["version_smoke"].pop(mode)
            with self.assertRaises(ValueError):validate(bad,"hc_late_tail_deps",COMMIT)
            bad=copy.deepcopy(r)
            bad["runtime_smoke"]["version_smoke"][mode]["exit"]=1
            with self.assertRaises(ValueError):validate(bad,"hc_late_tail_deps",COMMIT)
        for kind in ("gdn_alpha_dt","gdn_alpha","direct_scan"):
            bad=copy.deepcopy(r)
            bad["runtime_smoke"]=fixture(kind)["runtime_smoke"]
            with self.assertRaises(ValueError):validate(bad,"hc_late_tail_deps",COMMIT)

    def test_actual_downloaded_gdn_dt_full_link_evidence(self):
        import hashlib
        root=Path(__file__).resolve().parent/"fixtures"
        p=root/"gdn_alpha_dt_link_b9c3f62.json"
        q=root/"gdn_alpha_dt_validated_b9c3f62.json"
        for path,size,digest in ((p,4660,"ca777ed97a416730b87cb5581a58219c332f128f9687bee36db7949b94fb219b"),
                                 (q,638,"b01c9a6f016f71a2596130fbce85b924879d4498f8e8772d1b9d245923a50d84")):
            raw=path.read_bytes().replace(b"\r\n",b"\n")
            self.assertEqual(len(raw),size)
            self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
        r=load(p)
        self.assertEqual(validate(r,"gdn_alpha_dt","b9c3f626051ecf72b46cb2d6005eca951022230c"),load(q))
        self.assertEqual(set(r["runtime_smoke"]["version_smoke"]),set(DT_MODES))
        self.assertEqual(r["runtime_smoke"]["pe_audit"]["local_import_symbols_checked"],4258)
        self.assertEqual(r["runtime_smoke"]["pe_audit"]["x64_pe_files"],22)

    def test_actual_downloaded_hc_dependency_full_link_evidence(self):
        import hashlib
        root=Path(__file__).resolve().parent/"fixtures"
        p=root/"hc_late_tail_deps_link_3e70c7c.json"
        q=root/"hc_late_tail_deps_validated_3e70c7c.json"
        for path,size,digest in ((p,4667,"bee1da20258c388cc29586979d5be4e5c76cdadb5df45e893a86dbc6a4889f3d"),
                                 (q,643,"5f7aa7d68482c9f8884f01815fc1da4fdc6ba878674981b4f8d7d970ee0ccfe8")):
            raw=path.read_bytes().replace(b"\r\n",b"\n")
            self.assertEqual(len(raw),size)
            self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
        r=load(p)
        self.assertEqual(validate(r,"hc_late_tail_deps","3e70c7cf78f0ad25faa006f7ba2459866e068a6a"),load(q))
        self.assertEqual(set(r["runtime_smoke"]["version_smoke"]),set(HC_MODES))
        self.assertEqual(r["runtime_smoke"]["pe_audit"]["local_import_symbols_checked"],4258)
        self.assertEqual(r["runtime_smoke"]["pe_audit"]["x64_pe_files"],22)

    def test_bounded_duplicate_json_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.json"
            for raw in (b'{"schema":1,"schema":1}',b'{"nested":{"exit":0,"exit":1}}',b" "*131073):
                p.write_bytes(raw)
                with self.assertRaises(ValueError):load(p)

if __name__=="__main__":unittest.main()
