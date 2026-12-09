import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
import test05_pathfix as p

class PathFixTests(unittest.TestCase):
    def test_pins_and_archive_fail_closed(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"fake.zip"
            path.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                p.open_parent(path,Path(t)/"inner",p.PIN["base"])

    def test_parent_manifest_and_case_collision(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"test.zip"
            m={"test_id":"Test05","state":p.PIN["base"]["state"],"files":{"hip/a.dll":p.identity(b"x")}}
            with zipfile.ZipFile(f,"w") as z:
                z.writestr("hip/a.dll",b"x")
                z.writestr("portable-manifest.json",json.dumps(m))
            with zipfile.ZipFile(f) as z:
                self.assertEqual(p.validate_parent(z,p.PIN["base"])[1],m)
            with zipfile.ZipFile(f,"a") as z:
                z.writestr("hip/A.dll",b"x")
            with zipfile.ZipFile(f) as z,self.assertRaises(ValueError):
                p.validate_parent(z,p.PIN["base"])

    def test_only_launcher_and_guide_change(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            payload={p.EXE:b"old","hip/llama-server-impl.dll":b"engine",
                     "hip/rocblas.dll":b"rocblas",".kpack/blas_lib_gfx1151.kpack":b"pack",
                     "START_HIER.txt":b"guide"}
            (root/"licenses").mkdir()
            for rel,data in payload.items():
                f=root/rel
                f.parent.mkdir(parents=True,exist_ok=True)
                f.write_bytes(data)
            base={"engine_commit":p.ENGINE_COMMIT,"engine_artifact":16269786233,
                  "files":{k:p.identity(v) for k,v in payload.items()}}
            parent={"pathfix":{"schema":1,"scope":"process_local"},"files":base["files"]}
            with patch.object(p,"BASE_EXE",p.identity(b"old")),patch.object(p,"LAUNCHER",p.identity(b"new")):
                new=p.replace_launcher(root,base,b"new",parent,b"manifest")
            self.assertEqual((root/p.EXE).read_bytes(),b"new")
            self.assertEqual((root/"hip/llama-server-impl.dll").read_bytes(),b"engine")
            self.assertFalse(new["pathfix"]["engine_dlls_changed"])

if __name__=="__main__":
    unittest.main()
