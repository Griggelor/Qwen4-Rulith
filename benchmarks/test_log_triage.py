import json
import unittest
from support_report import summarize
from test_runtime_evidence import REQ,PROGRESS

class TriageTests(unittest.TestCase):
    def test_fault_context_and_redaction(self):
        lines=["Q4R_ROCBLAS_PATH schema=1 local=1 replaced=1",
               "srv main: model loaded","srv main: listening on http://127.0.0.1:8080",PROGRESS,
               "private C:/secret/model exception 0xC0000005",
               "private C:/secret/rocblas.dll", "Tensile::LoadLibraryFilePreload /private"]
        x=summarize(lines)["triage"]
        self.assertEqual(x["pathfix_launch_markers"],1)
        self.assertEqual(x["last_pathfix"],{"schema":1,"local":1,"replaced":1})
        self.assertEqual(x["signature_counts"]["nearby_rocblas_tensile_access_violation_signatures"],1)
        self.assertEqual(x["recent_fault_signatures"][-1]["last_observed_context"],200256)
        self.assertEqual(x["recent_fault_signatures"][-1]["stage"],"generation_observed")
        self.assertNotIn("secret",json.dumps(x))
        self.assertNotIn("/private",json.dumps(x))
    def test_restart_and_bounded_faults(self):
        x=summarize([REQ,"Q4R_ROCBLAS_PATH schema=1 local=1 replaced=0",
                     "Q4R_ROCBLAS_PATH engine_load_error=126",
                     "Q4R_ROCBLAS_PATH error=private_path"]+["HIP error: out of memory"]*30)["triage"]
        self.assertEqual(x["last_engine_load_win32_code"],126)
        self.assertEqual(x["signature_counts"]["pathfix_preflight_error"],1)
        self.assertEqual(x["signature_counts"]["gpu_api_error_signature"],30)
        self.assertEqual(x["signature_counts"]["out_of_memory_signature"],30)
        self.assertEqual(len(x["recent_fault_signatures"]),16)
        self.assertIsNone(x["last_observed_context"])
    def test_no_inferred_crash_from_dll_only_or_far_lines(self):
        x=summarize(["rocblas.dll","Tensile::LoadLibraryFilePreload"]+["other"]*40+["0xc0000005"])["triage"]
        self.assertNotIn("nearby_rocblas_tensile_access_violation_signatures",x["signature_counts"])
        self.assertEqual(x["signature_counts"]["windows_access_violation_signature"],1)
        self.assertEqual(summarize([])["triage"]["signature_counts"],{})
