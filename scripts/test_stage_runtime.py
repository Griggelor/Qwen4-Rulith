import tempfile
import unittest
from pathlib import Path
from stage_runtime import discover_closure, named_kpacks, manifest_entry


class PackagingTests(unittest.TestCase):
    def test_import_closure_retains_unknowns_and_cycles(self):
        graph = {"server": ["A.DLL", "unknown.dll"], "a": ["b.dll"], "b": ["a.dll"]}
        found, unknown = discover_closure(["server.exe"], {"server.exe": "server", "a.dll": "a", "b.dll": "b"}, graph.__getitem__)
        self.assertEqual(set(found), {"server.exe", "a.dll", "b.dll"})
        self.assertEqual(unknown, ["unknown.dll"])

    def test_kpacks(self):
        self.assertEqual(named_kpacks(b"../.kpack/blas_lib_@GFXARCH@.kpack\0../.kpack/solver_lib_@GFXARCH@.kpack"),
                         {"blas_lib", "solver_lib"})

    def test_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a"
            p.write_bytes(b"abc")
            self.assertEqual(manifest_entry(p, "test"),
                             {"bytes": 3, "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", "origin": "test"})


if __name__ == "__main__":
    unittest.main()
