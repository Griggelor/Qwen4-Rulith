import os
import tempfile
import unittest
from pathlib import Path
from package_portable import layout, safe, source_for, verify, OMP, smoke_environment, diagnostic_release_note, assemble
from pathfix_source import require_same_catalog


class PortableTests(unittest.TestCase):
    def test_layout(self):
        self.assertEqual(layout("bin/hip/hipblas.dll").as_posix(),"hip/hipblas.dll")
        self.assertEqual(layout("bin/.kpack/blas_lib_gfx1151.kpack").as_posix(),".kpack/blas_lib_gfx1151.kpack")

    def test_invalid_paths(self):
        for p in ("../x","bin/hip/../x","C:/x","bin/hip/CON.dll","bin/hip/a//b"):
            with self.subTest(p=p),self.assertRaises(ValueError):
                safe(p)

    def test_sources(self):
        sdk=Path("sdk")
        self.assertEqual(source_for("bin/hip/hipblas.dll",{"origin":"ROCm SDK"},sdk,None),sdk/"bin/hipblas.dll")
        self.assertEqual(source_for("bin/.kpack/blas_lib_gfx1151.kpack",{"origin":"ROCm SDK kernel pack"},sdk,None),sdk/".kpack/blas_lib_gfx1151.kpack")
        for p in (OMP,"bin/hip/unknown.dll","bin/.kpack/blas_lib_gfx1100.kpack"):
            with self.assertRaises(ValueError):
                source_for(p,{"origin":"ROCm SDK"},sdk,None)

    def test_debug_nonredist_rejected(self):
        with self.assertRaises(ValueError):
            source_for("bin/hip/msvcp140.dll",{"origin":"VS redistributable"},Path("sdk"),
                       lambda *_:Path("debug_nonredist/msvcp140.dll"))

    def test_smoke_environment_case_and_path(self):
        for key in ("SYSTEMROOT","SystemRoot","systemroot"):
            env=smoke_environment({key:"C:/Windows","Path":"old SDK","LLAMA_QSA_SPARSE":"1",
                                   "GGML_CUDA_DISABLE_GRAPHS":"1","ROCM_PATH":"old","TEMP":"keep"})
            self.assertEqual(env["SYSTEMROOT"],"C:/Windows")
            self.assertEqual(env["PATH"],os.pathsep.join([str(Path("C:/Windows")/"System32"),str(Path("C:/Windows"))]))
            self.assertEqual(env["TEMP"],"keep")
            self.assertNotIn("LLAMA_QSA_SPARSE",env)
            self.assertNotIn("ROCM_PATH",env)
            self.assertNotIn("GGML_CUDA_DISABLE_GRAPHS",env)

    def test_test05_guide_preserves_experiment_boundary(self):
        note=diagnostic_release_note("Test05")
        for marker in ("Test05", "standardmaessig aus", "Greedy", "keine validierte Unsloth-Dual-Auswahl",
                       "Keine Modell-, Drafter- oder NPU-Dateien", "Test02"):
            self.assertIn(marker,note)
        self.assertIn("RadixArk",diagnostic_release_note("Test04"))
        self.assertNotIn("Dualadaptive",diagnostic_release_note("Test03"))
        self.assertIn("keine Performanceoptimierung",diagnostic_release_note("Test02"))
        note6=diagnostic_release_note("Test06")
        for marker in ("Test06","PathFix",".kpack","opt-in","Greedy"):
            self.assertIn(marker,note6)
        note8=diagnostic_release_note("Test08")
        for marker in ("Test08","PathFix",".kpack","Wave32","Q8-Expert-Reuse","Opt-in"):
            self.assertIn(marker,note8)
        note9=diagnostic_release_note("Test09")
        for marker in ("Test09","PathFix",".kpack","Wave32","Einzelworker","Opt-in"):
            self.assertIn(marker,note9)
        note10=diagnostic_release_note("Test10")
        for marker in ("Test10","PathFix",".kpack","Flash-Next","Q4R_PERF_AUTO=0","standardmaessig aktiviert","keine NPU"):
            self.assertIn(marker,note10)
        self.assertNotIn("Schnellpfade und Dualadaptive sind standardmaessig aus",note10)
        note11=diagnostic_release_note("Test11")
        for marker in ("Test11","PathFix",".kpack","Flash-Next","Q4R_PERF_AUTO=0","Q4R_MOE_DEFAULTS","EXL3-Kernel unveraendert"):
            self.assertIn(marker,note11)
        self.assertNotIn("Schnellpfade und Dualadaptive sind standardmaessig aus",note11)
        note12=diagnostic_release_note("Test12")
        for marker in ("Test12","PathFix",".kpack","Q4R_RUNTIME_LOG=0","Q4R_REQUEST","Sampler-Kopien","Flash-Next"):
            self.assertIn(marker,note12)
        note13=diagnostic_release_note("Test13")
        for marker in ("Test13","PathFix",".kpack","Q4R_QSA_PAIR_DECODE=0","Q4R_RUNTIME_LOG=0"):
            self.assertIn(marker,note13)
        note14=diagnostic_release_note("Test14")
        for marker in ("Test14","PathFix",".kpack","Q4R_QSA_DPP=0","Q4R_FLASH_Q8_REUSE=0","Q4R_RUNTIME_LOG=0"):
            self.assertIn(marker,note14)
        note15=diagnostic_release_note("Test15")
        for marker in ("Test15","PathFix",".kpack","Q4R_QSA_DPP=0","Q4R_FLASH_Q8_REUSE=0","Q4R_FLASH_LOWBIT_REUSE=0","Q4R_RUNTIME_LOG=0"):
            self.assertIn(marker,note15)
        note18=diagnostic_release_note("Test18")
        for marker in ("Test18","QSA-Checkpoint-Restore","interne MTP-Profilaufnahme","PathFix",".kpack","standardmaessig aus"):
            self.assertIn(marker,note18)
        note16=diagnostic_release_note("Test16")
        for marker in ("Test16","PathFix",".kpack","Q4R_QSA_DPP=0","Q4R_FLASH_LOWBIT_REUSE=0","Q4R_TOPK_TIE_SCAN=1","standardmaessig aus"):
            self.assertIn(marker,note16)
        with self.assertRaises(ValueError):
            diagnostic_release_note("Test07")

    def test_test06_mandatory_pathfix_historical_unchanged(self):
        for version, archive in (("Test06",None),("Test08",None),("Test09",None),("Test10",None),("Test11",None),("Test12",None),("Test13",None),("Test14",None),("Test15",None),("Test16",None),("Test17",None),("Test18",None),("Test19",None),("Test20",None),("Test05",Path("fake.zip"))):
            with self.assertRaisesRegex(ValueError,"requires exact PathFix"):
                assemble(None,None,None,{"test_id":version},None,None,archive)

    def test_pathfix_requires_identical_catalog(self):
        paths=("hip/rocblas.dll","hip/rocblas/library/gfx1151/TensileLibrary_lazy_gfx1151.dat",
               ".kpack/blas_lib_gfx1151.kpack","hip/rocblas/library/gfx1151/sub.dat")
        base={k:{"bytes":1,"sha256":"a"*64} for k in paths}
        require_same_catalog(base,base)
        for key in paths:
            drift=dict(base)
            del drift[key]
            with self.assertRaises(ValueError):
                require_same_catalog(base,drift)
            drift=dict(base)
            drift[key]={"bytes":1,"sha256":"b"*64}
            with self.assertRaises(ValueError):
                require_same_catalog(base,drift)

    def test_hash_check(self):
        verify(b"",{"bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"})
        with self.assertRaises(ValueError):
            verify(b"x",{"bytes":0,"sha256":"invalid"})


if __name__=="__main__":
    unittest.main()
