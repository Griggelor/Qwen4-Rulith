import copy,json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
import package_profiles as p

class ProfilePackage(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.pin=p.read(Path(__file__).with_name("profile-parent-pin.json"))
        self.files={p.EXE:b"fake pathfix","hip/llama-server-impl.dll":b"server","hip/ggml-hip.dll":b"hip",
            ".kpack/blas_lib_gfx1151.kpack":b"pack","hip/rocblas/library/gfx1151/TensileLibrary_lazy_gfx1151.dat":b"catalog",
            "licenses/portable-policy.json":p.canonical({"test_id":"Test20","engine_commit":self.pin["engine_commit"],
                "research_source_sha256":self.pin["source_sha256"],"artifact_id":123}),
            "licenses/original-runtime-contract.json":b"{}", "START_HIER.txt":b"guide"}
        self.records={k:{"sha256":p.sha(v),"bytes":len(v),"origin":"fixture"} for k,v in self.files.items()}
        self.m={"test_id":"Test20","state":"PATHFIX_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED","engine_commit":self.pin["engine_commit"],
            "package_commit":self.pin["base_commit"],"engine_artifact":123,"gpu_test":"NOT_RUN","files":self.records,
            "version_smoke":{"state":"PASS","hostile_catalog_override":True},"profile_probe":{"state":"NATIVE_HEADER_PROFILE_PROBE_PASS","cases":[{}]*50},
            "pathfix":{"launcher_sha256":p.sha(self.files[p.EXE])},"limitations":[]}
        self.wrapper=self.root/"wrapper.exe";self.wrapper.write_bytes(b"fake wrapper")
        self.wr=p.archive_id(self.wrapper)
    def outer(self,m=None,extra=None):
        inner=self.root/"source.zip";outer=self.root/"outer.zip"
        with zipfile.ZipFile(inner,"w") as z:
            for k,v in self.files.items():z.writestr(k,v)
            z.writestr("portable-manifest.json",p.canonical(self.m if m is None else m))
            if extra:z.writestr(extra,b"bad")
        with zipfile.ZipFile(outer,"w") as z:z.write(inner,self.pin["base_member"])
        return outer,dict(p.archive_id(outer),id=11)
    def test_derivation_exact_bytes_and_no_unqualified_zip(self):
        outer,identity=self.outer()
        with patch.object(p,"LAUNCHER",self.records[p.EXE]):
            raw,m,inner=p.unpack_parent(outer,identity,self.pin,self.root/"parent.zip",self.root/"base")
        d=p.stage_profile(self.root/"base",raw,m,"fresh-score",self.wrapper,self.wr,self.root/"variant",{"inner":inner})
        self.assertEqual((self.root/"variant"/p.CHILD).read_bytes(),self.files[p.EXE])
        self.assertEqual((self.root/"variant"/p.EXE).read_bytes(),b"fake wrapper")
        self.assertEqual((self.root/"variant"/p.CONFIG).read_bytes(),b"fresh-score\n")
        for k,v in self.files.items():
            if k not in (p.EXE,"START_HIER.txt"):self.assertEqual((self.root/"variant"/k).read_bytes(),v)
        self.assertEqual(m,self.m)
        with self.assertRaises(ValueError):p.finalize(self.root/"variant",d,self.root/"bad.zip")
        self.assertFalse((self.root/"bad.zip").exists())
    def test_graph_policy_and_pinned_profiles(self):
        self.assertEqual(self.pin["profiles"],list(p.ALLOWED))
        self.assertEqual([k for k,v in p.ALLOWED.items() if v],["reference-graphs-off","fresh-score-check"])
        for name,off in p.ALLOWED.items():
            with self.subTest(name=name):
                self.assertEqual(off,name.endswith("-check") or name=="reference-graphs-off")
        with self.assertRaises(ValueError):
            p.validate_pin(dict(self.pin,profiles=["direct-scan"]))
    def test_bad_parent_hash(self):
        outer,identity=self.outer();identity["sha256"]="0"*64
        with self.assertRaises(ValueError):p.unpack_parent(outer,identity,self.pin,self.root/"parent.zip",self.root/"base")
    def test_bad_parent_extra(self):
        outer,identity=self.outer(extra="hip/unknown.dll")
        with patch.object(p,"LAUNCHER",self.records[p.EXE]),self.assertRaises(ValueError):
            p.unpack_parent(outer,identity,self.pin,self.root/"parent.zip",self.root/"base")
    def test_wrong_parent_commit(self):
        m=copy.deepcopy(self.m);m["engine_commit"]="0"*40
        outer,identity=self.outer(m)
        with self.assertRaises(ValueError):p.unpack_parent(outer,identity,self.pin,self.root/"parent.zip",self.root/"base")
    def test_unsafe_path(self):
        outer,identity=self.outer(extra="../outside")
        with self.assertRaises(ValueError):p.unpack_parent(outer,identity,self.pin,self.root/"parent.zip",self.root/"base")
if __name__=="__main__":unittest.main()
