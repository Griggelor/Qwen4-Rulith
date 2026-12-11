import json
import unittest
from support_report import summarize
from test_runtime_evidence import REQ,PROGRESS

class TriageTests(unittest.TestCase):
    def test_checkpoint_reprocessing_and_capacity_assertion_are_distinct(self):
        lines=["Q4R_ROCBLAS_PATH schema=1 local=1 replaced=0",PROGRESS,
               "private: checkpoint at 125000 restored in 42.1 ms",
               "private: read checkpoint at 125000 tokens back from the disk tier in 8 ms",
               "private: restored context checkpoint (pos_min = 0, pos_max = 125000, n_tokens = 125000, n_past = 124999, size = 10.250 MiB)",
               "private: forcing full prompt re-processing due to lack of cache data (likely due to SWA or hybrid/recurrent memory, see secret_url)",
               "C:/private/source.cpp: GGML_ASSERT(n_bid <= n_blocks) failed"]
        report=summarize(lines)
        triage=report["triage"]
        self.assertEqual(triage["checkpoint_observation_counts"],{
            "checkpoint_restore_timing_observed":1,"checkpoint_disk_read_observed":1,
            "checkpoint_restore_trace_observed":1,"checkpoint_full_reprocess_observed":1})
        self.assertEqual(triage["recent_checkpoint_observations"][0]["duration_ms"],42.1)
        self.assertEqual(triage["recent_checkpoint_observations"][2]["n_past"],124999)
        self.assertEqual(triage["signature_counts"]["qsa_block_capacity_assertion_signature"],1)
        self.assertNotIn("checkpoint_full_reprocess_observed",triage["signature_counts"])
        self.assertNotIn("secret_url",json.dumps(report))
        self.assertNotIn("C:/private",json.dumps(report))
        from test16_intake import assess
        self.assertIn("qsa_block_capacity_assertion_signature",assess(report,"qwen4")["fault_signature_counts"])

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
