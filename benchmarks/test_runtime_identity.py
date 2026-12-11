import hashlib,json,tempfile,unittest
from pathlib import Path
from runtime_identity import verify_runtime,REQUIRED,compare_records

class RuntimeIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve();self.hip=self.root/"hip"
        self.files={}
        for rel in REQUIRED:
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True)
            data=rel.encode();p.write_bytes(data)
            self.files[rel]={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
        self.m=dict(schema=1,state="PATHFIX_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED",gpu_test="NOT_RUN",test_id="Test16",files=self.files)
        self.path=self.root/"portable-manifest.json";self.save()
    def save(self):self.path.write_text(json.dumps(self.m),encoding="utf-8")
    def test_test17_manifest_and_record_roundtrip(self):
        self.m["test_id"]="Test17";self.save()
        a=verify_runtime(self.hip,required=True)
        self.assertEqual(a["test_id"],"Test17")
        self.assertEqual(compare_records(a,a),(a,a))
        self.m["test_id"]="Test18";self.save()
        b=verify_runtime(self.hip,required=True)
        self.assertEqual(compare_records(b,b),(b,b))
        for unknown in ("Test19","Test00","Test018","Test18 "):
            self.m["test_id"]=unknown;self.save()
            with self.assertRaises(ValueError):verify_runtime(self.hip)
            with self.assertRaises(ValueError):compare_records(a,dict(a,test_id=unknown),True)

    def test_exact_inventory_and_content(self):
        a=verify_runtime(self.hip,required=True)
        self.assertEqual(a["files"],len(REQUIRED));self.assertEqual(a,verify_runtime(self.hip))
        self.assertNotIn(str(self.root),json.dumps(a))
        p=self.hip/"extra.dll";p.write_bytes(b"x")
        with self.assertRaises(ValueError):verify_runtime(self.hip)
        p.unlink()
        p=self.root/REQUIRED[-1];p.write_bytes(b"x"*p.stat().st_size)
        with self.assertRaises(ValueError):verify_runtime(self.hip)
    def test_missing_manifest_and_catalog(self):
        self.path.unlink()
        self.assertIsNone(verify_runtime(self.hip))
        with self.assertRaises(ValueError):verify_runtime(self.hip,required=True)
        self.save();(self.root/REQUIRED[-1]).unlink()
        with self.assertRaises(ValueError):verify_runtime(self.hip)
    def test_path_escape_case_collision_and_duplicate_field(self):
        for rel in (".","../outside","hip/../outside","hip/LLAMA-SERVER.EXE","hip\\evil.dll"):
            self.files[rel]=dict(self.files[REQUIRED[0]]);self.save()
            with self.assertRaises(ValueError):verify_runtime(self.hip)
            del self.files[rel]
        self.save()
        self.path.write_text(self.path.read_text().replace('"schema": 1','"schema": 1, "schema": 1'))
        with self.assertRaises(ValueError):verify_runtime(self.hip)

    def test_record_validation(self):
        a=verify_runtime(self.hip)
        self.assertEqual(compare_records(a,a),(a,a))
        for bad in ({"runtime_sha256":"a"*64},dict(a,files=0),dict(a,manifest_sha256="bad")):
            with self.assertRaises(ValueError):compare_records(a,bad,True)
        with self.assertRaises(ValueError):compare_records(None,a,True)

    def test_manifest_type_and_schema(self):
        for raw in ('[]','null',self.path.read_text().replace('"schema": 1','"schema": true')):
            self.path.write_text(raw,encoding="utf-8")
            with self.assertRaises(ValueError):verify_runtime(self.hip)
        self.save()
        with self.assertRaises(ValueError):compare_records(dict(verify_runtime(self.hip),schema=True),None)

    def test_reparse_attribute_without_is_junction(self):
        import stat
        from types import SimpleNamespace
        from unittest.mock import Mock
        from runtime_identity import link
        p=Mock()
        p.lstat.return_value=SimpleNamespace(st_mode=stat.S_IFDIR,st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
        self.assertTrue(link(p))
        p.lstat.return_value=SimpleNamespace(st_mode=stat.S_IFDIR,st_file_attributes=0)
        self.assertFalse(link(p))
        p.lstat.return_value=SimpleNamespace(st_mode=stat.S_IFLNK,st_file_attributes=0)
        self.assertTrue(link(p))

    def test_link_checked_before_resolution_and_optional_manifest(self):
        from unittest.mock import patch
        from runtime_identity import link
        for rejected in (self.hip,self.path):
            with patch("runtime_identity.link",side_effect=lambda p:p==rejected or link(p)):
                with self.assertRaises(ValueError):verify_runtime(self.hip)
        self.path.unlink()
        with patch("runtime_identity.link",side_effect=lambda p:p==self.path or link(p)):
            with self.assertRaises(ValueError):verify_runtime(self.hip)

    def test_selected_server_checked_before_resolve(self):
        from unittest.mock import patch
        from runtime_identity import link,resolve_server
        server=self.hip/"llama-server.exe"
        self.assertEqual(resolve_server(server),server)
        for rejected in (server,self.hip):
            with patch("runtime_identity.link",side_effect=lambda p:p==rejected or link(p)):
                with self.assertRaises(ValueError):resolve_server(server)
        with self.assertRaises(ValueError):resolve_server(self.hip/"ggml-hip.dll")
