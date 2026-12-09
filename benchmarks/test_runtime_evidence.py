import unittest
from support_report import summarize,require_feature_evidence

REQ="Q4R_REQUEST schema=1 ctx=200512 cached=0 pp=200000 gen=512 drafted=800 accepted=400 verifies=112 pp_ms=1000.000 gen_ms=10000.000 clone_kept=5 clone_skipped=110 restores=2"
WINDOW="Q4R_SERVER_WINDOW schema=1 passes=64 rows=192 wall_us=3000000 draft_us=800000 decode_us=1000000 catchup_us=200000 sample_us=100000 gap_us=300000"
PROGRESS="Q4R_DECODE_PROGRESS schema=1 ctx=200256 cached=0 pp=200000 gen=256 drafted=400 accepted=200 verifies=56 window_tokens=150 window_us=3000000 clone_skipped=55 restores=1"
DEFAULT="Q4R_RUNTIME_DEFAULTS schema=1 family=1 skip_clone=1 tail_init=1 log=1"
MTP="Q4R_SPEC_NORMALIZED schema=1 old=2 new=1 kind=1"
AUTO="Q4R_PERF_AUTO schema=1 family=1 master=1 requested=4294905855 added=4294905855 effective=4294905855 explicit=0 mtp=1 dflash=0"
MOE="Q4R_MOE_DEFAULTS schema=1 family=1 compact=0 scan=1"
PLE="Q4R_PLE_SMALL active=1 kind=direct rows=16 row_bytes=90"
COMPACT="Q4R_Q8_COMPACT_MOE J=32 tokens=8192 K=2048 M=512 experts=256 picks=8 rect_blocks=65536 compact_blocks=2048"
SCAN="Q4R_MOE_DESCRIPTOR_SCAN active=1 experts=256 J=32 slots=2304"
TAIL="Q4R_MOE_TAIL_INIT active=1 experts=256 J=32 tokens=8192 slots=2304"
CHECK="Q4R_MOE_DESCRIPTOR_SCAN_CHECK pass=1 experts=256 J=32"
TAILCHECK="Q4R_MOE_TAIL_INIT_CHECK pass=1 experts=256 J=32"

class RuntimeTests(unittest.TestCase):
    def test_bounded_numeric_summary(self):
        r=summarize(["private path "+REQ]*40+[PROGRESS,WINDOW])
        x=r["runtime"]
        self.assertEqual(len(x["recent_request_events"]),32)
        self.assertEqual(x["final_event_totals"]["events"],40)
        self.assertEqual(x["final_event_totals"]["clone_skipped"],4400)
        self.assertAlmostEqual(x["recent_request_events"][0]["decode_tps"],51.1)
        self.assertEqual(x["recent_progress"][0]["window_tps"],50)
        self.assertEqual(x["server_window_totals"]["passes"],64)
        self.assertNotIn("private path",str(r))
        for bad in (REQ+" private/path",REQ.replace("accepted=400","accepted=801"),
                    REQ.replace("restores=2","restores=6"),WINDOW.replace("passes=64","passes=65"),
                    PROGRESS.replace("window_us=3000000","window_us=0"),TAIL.replace("slots=2304","slots=2305")):
            self.assertEqual(summarize([bad])["marker_counts"]["runtime.invalid"],1)

    def test_weighted_long_run_context_bands(self):
        slow=PROGRESS.replace("window_tokens=150","window_tokens=60").replace("window_us=3000000","window_us=6000000")
        early=PROGRESS.replace("ctx=200256","ctx=32000")
        zero=REQ.replace("gen_ms=10000.000","gen_ms=0.000")
        x=summarize([PROGRESS]*40+[slow,early,REQ,zero])["runtime"]
        self.assertEqual(len(x["recent_progress"]),32)
        band=x["weighted_progress_by_context_end"]["226000"]
        self.assertEqual(band["events"],41)
        self.assertAlmostEqual(band["weighted_tps"],6060/126)
        self.assertEqual(band["min_window_tps"],10)
        self.assertEqual(band["max_window_tps"],50)
        self.assertEqual(x["weighted_progress_by_context_end"]["32768"]["events"],1)
        final=x["weighted_final_events"]
        self.assertEqual(final["events"],2)
        self.assertEqual(final["decode_tokens_timed"],511)
        self.assertAlmostEqual(final["weighted_decode_tps"],51.1)
        self.assertEqual(final["weighted_draft_acceptance"],0.5)
        self.assertEqual(x["weighted_final_by_context_end"]["226000"]["events"],2)
        self.assertIsNone(summarize([])["runtime"]["weighted_final_events"]["weighted_decode_tps"])

    def test_profile_requires_actual_runtime_and_cli(self):
        lines=[AUTO,MOE,DEFAULT,MTP,REQ,PLE]
        require_feature_evidence(summarize(lines),"fixed4","auto-profile-runtime")
        for i in range(len(lines)):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(lines[:i]+lines[i+1:]),"fixed4","auto-profile-runtime")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(lines),"fixed4","auto-profile-moe")
        require_feature_evidence(summarize(lines+[COMPACT,SCAN,TAIL,CHECK,TAILCHECK]),"fixed4","auto-profile-runtime-check")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(lines+[COMPACT,SCAN,TAIL,CHECK]),"fixed4","auto-profile-runtime-check")

    def test_isolated_clone_and_tail(self):
        clone=DEFAULT.replace("family=1","family=0").replace("tail_init=1","tail_init=0")
        require_feature_evidence(summarize([clone,MTP,REQ]),"fixed4","sampler-clone-skip")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([clone,MTP,REQ.replace("clone_skipped=110","clone_skipped=0")]),"fixed4","sampler-clone-skip")
        tail=DEFAULT.replace("family=1","family=0").replace("skip_clone=1","skip_clone=0")
        req=REQ.replace("clone_skipped=110","clone_skipped=0")
        group=[tail,req,COMPACT,SCAN,TAIL]
        require_feature_evidence(summarize(group),"off","q8-compact-tail")
        require_feature_evidence(summarize(group+[CHECK,TAILCHECK]),"off","q8-compact-tail-check")
        for lines in (group[:-1],group+[CHECK,TAILCHECK]):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(lines),"off","q8-compact-tail")
