import unittest,tempfile
from pathlib import Path
from test_runtime_evidence import REQ,PROGRESS,AUTO,MOE,DEFAULT,PLE
from support_report import summarize
from test16_intake import assess,read_log
from log_input import summarize_file

LAUNCH="Q4R_ROCBLAS_PATH schema=2 local=1 replaced=0"
def rows():
    return [LAUNCH,AUTO,MOE,DEFAULT,PLE,REQ,PROGRESS]
def report(lines):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"secret.log"
        path.write_text("\n".join(lines)+"\n",encoding="utf-8")
        return summarize_file(path,summarize)

class IntakeTests(unittest.TestCase):
    def test_target_range_and_weighted_thresholds(self):
        fast=PROGRESS.replace("window_tokens=150","window_tokens=240")
        slow=PROGRESS.replace("ctx=200256","ctx=190000").replace("window_tokens=150","window_tokens=30")
        edge=PROGRESS.replace("ctx=200256","ctx=210000")
        outside=PROGRESS.replace("ctx=200256","ctx=210001")
        early=PROGRESS.replace("ctx=200256","ctx=189999")
        r=summarize([fast]*40+[slow,edge,outside,early,REQ])["runtime"]["target_context_end_observations"]
        p=r["progress"]
        self.assertEqual(p["events"],42);self.assertEqual(p["tokens"],9780)
        self.assertEqual(p["wall_us"],126000000)
        self.assertAlmostEqual(p["weighted_tps"],9780/126)
        self.assertEqual((p["min_context_end"],p["max_context_end"]),(190000,210000))
        self.assertEqual(p["thresholds"]["50"],dict(windows=41,tokens=9750,wall_us=123000000))
        self.assertEqual(p["thresholds"]["80"]["windows"],40)
        self.assertEqual(r["final_events"]["events"],1)
        self.assertEqual(r["final_events"]["decode_tokens_timed"],511)
    def test_ordinary_observation_never_release(self):
        r=assess(report(rows()),"qwen4")
        self.assertEqual(r["state"],"ORDINARY_LOG_OBSERVATION_ONLY")
        self.assertEqual(r["target_context_state"],"OBSERVED_WINDOWS_ONLY")
        self.assertEqual(r["controlled_200k_performance"],"NOT_ESTABLISHED")
        self.assertEqual(r["physical_parity"],"NOT_ESTABLISHED")
        self.assertNotIn("secret.log",str(r))
        self.assertIn("ple.small.direct",r["observed_dispatch_markers"])
    def test_missing_repeated_wrong_family_and_faults(self):
        for log,issue in ((rows()[1:],"MISSING_LAUNCH_MARKER"),
            (rows()+[LAUNCH],"MULTIPLE_LAUNCH_MARKERS"),(rows()+[DEFAULT],"REPEATED_RUNTIME_DEFAULTS"),
            (rows()+["HIP error: private exception"],"FAULT_SIGNATURES_REQUIRE_PRIVATE_REVIEW"),
            (rows()+[REQ.replace("accepted=400","accepted=801")],"MALFORMED_KNOWN_MARKERS"),
            (rows()+["Q4R_TOPK_TIE_SCAN_CHECK mismatch rows=1 cols=20000 k=512"],"NATIVE_PARITY_FAILURE_OBSERVED")):
            r=assess(report(log),"qwen4")
            self.assertIn(issue,r["issues"]);self.assertEqual(r["target_context_state"],"REVIEW_REQUIRED")
            self.assertNotIn("private exception",str(r))
        r=assess(report(rows()),"flash_next")
        self.assertIn("AUTOMATIC_PROFILE_FAMILY_NOT_ESTABLISHED",r["issues"])
        self.assertEqual(r["target_context_state"],"NOT_APPLICABLE_TO_PRIMARY_TARGET")
    def test_incomplete_and_missing_target_windows(self):
        r=assess(report(rows()[:-1]),"qwen4")
        self.assertEqual(r["target_context_state"],"NO_PROGRESS_WINDOWS_IN_TARGET_END_RANGE")
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"a.log";path.write_text("\n".join(rows()),encoding="utf-8")
            r=read_log(path,"qwen4")
            self.assertIn("INCOMPLETE_OR_EMPTY_INGESTION",r["issues"])
            self.assertEqual(r["target_context_state"],"REVIEW_REQUIRED")
    def test_check_instrumentation_separate(self):
        r=assess(report(rows()+["Q4R_QSA_PAIR_DECODE_CHECK pass=1 queries=1"]),"qwen4")
        self.assertIn("PARITY_CHECK_MARKERS_PRESENT",r["issues"])
        self.assertNotIn("qsa.pair_check.1",r["observed_dispatch_markers"])
