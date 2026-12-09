import tempfile
import unittest
from pathlib import Path
from compare_runtime import category, compare, safe, catalog, OWN, CRT

class RuntimeDiffTests(unittest.TestCase):
    def test_group_and_state(self):
        def row(n): return {"bytes": n, "sha256": str(n), "path": "unused"}
        a = {"hip/rocblas.dll":row(1), "hip/rocblas/library/a.dat":row(2),
             "hip/llama.dll":row(3), "hip/libomp140.x86_64.dll":row(4)}
        b = {**a, "hip/llama.dll":row(5), "hip/libomp140.x86_64.dll":row(6)}
        r = compare(a,b)
        self.assertTrue(r["rocblas_and_catalog_identical"])
        self.assertFalse(r["runtime_identical"])
        self.assertEqual(r["groups"]["rocblas"], {"IDENTICAL":2})
        del b["hip/rocblas/library/a.dat"]
        self.assertFalse(compare(a,b)["rocblas_and_catalog_identical"])
        self.assertEqual(compare(a,b)["groups"]["rocblas"]["ONLY_OFFICIAL"],1)
        self.assertEqual(category(".kpack/blas_lib_gfx1151.kpack"),"kpack")

    def test_reject_unsafe_paths(self):
        for name in ("../a","a/../b","/a","a//b","C:/a","hip/CON.dll","a/b."):
            with self.subTest(name=name),self.assertRaises(ValueError):
                safe(name)

    def test_incomplete_runtime_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            (p/"hip").mkdir()
            (p/".kpack").mkdir()
            with self.assertRaises(ValueError):
                catalog(p)
            for name in OWN | CRT | {"rocblas.dll","hipblas.dll","amdhip64_7.dll"}:
                (p/"hip"/name).write_bytes(name.encode())
            self.assertEqual(len(catalog(p)),len(OWN | CRT | {"rocblas.dll","hipblas.dll","amdhip64_7.dll"}))

if __name__ == "__main__":
    unittest.main()
