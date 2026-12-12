import unittest
from support_report import summarize
from test16_intake import assess
from test_runtime_evidence import REQ,PROGRESS
from speculation_observations import CATEGORIES

def zero(s,verify=0):
    return (s.replace("drafted=400 accepted=200 verifies=56",f"drafted=0 accepted=0 verifies={verify}")
             .replace("drafted=800 accepted=400 verifies=112",f"drafted=0 accepted=0 verifies={verify}"))
def obs(lines):return summarize(lines)["runtime"]["speculation_counter_observations"]

class SpeculationObservationTests(unittest.TestCase):
    def test_partition_progress_without_cumulative_draft_sum(self):
        fast=PROGRESS.replace("window_tokens=150","window_tokens=240")
        slow=zero(PROGRESS).replace("window_tokens=150","window_tokens=30")
        r=obs([fast]*40+[slow,zero(PROGRESS,1),PROGRESS.replace("ctx=200256","ctx=189999")])
        p=r["target_context_end"]["progress"]
        self.assertEqual(p[CATEGORIES[0]]["markers"],40)
        self.assertEqual(p[CATEGORIES[0]]["weighted_tps"],80)
        self.assertEqual(p[CATEGORIES[0]]["threshold_marker_counts"]["80"],40)
        self.assertNotIn("drafted",p[CATEGORIES[0]])
        self.assertEqual(p[CATEGORIES[1]]["markers"],1)
        self.assertEqual(p[CATEGORIES[2]]["weighted_tps"],10)
        self.assertEqual(r["all"]["progress"][CATEGORIES[0]]["markers"],41)
        self.assertEqual(r["proposer_identity"],"NOT_ESTABLISHED")
    def test_final_rates_and_partition_reconcile(self):
        events=[REQ,zero(REQ),zero(REQ,2),REQ.replace("gen_ms=10000.000","gen_ms=0.000")]
        r=summarize(events)
        f=r["runtime"]["speculation_counter_observations"]["all"]["final"]
        self.assertEqual(f[CATEGORIES[0]]["drafted"],1600)
        self.assertEqual(f[CATEGORIES[0]]["acceptance"],.5)
        self.assertEqual(f[CATEGORIES[0]]["timed_output_tokens"],511)
        self.assertEqual(f[CATEGORIES[0]]["weighted_tps"],51.1)
        self.assertEqual(sum(v["markers"] for v in f.values()),r["runtime"]["weighted_final_events"]["events"])
        self.assertEqual(sum(v["timed_output_tokens"] for v in f.values()),r["runtime"]["weighted_final_events"]["decode_tokens_timed"])
        self.assertEqual(sum(v["elapsed_us"] for v in f.values()),r["runtime"]["weighted_final_events"]["decode_us"])
    def test_invalid_and_empty_do_not_qualify(self):
        r=summarize([REQ.replace("accepted=400","accepted=801"),PROGRESS.replace("window_us=3000000","window_us=0")])
        x=r["runtime"]["speculation_counter_observations"]
        for scope in ("all","target_context_end"):
            for kind in ("final","progress"):
                for label in CATEGORIES:
                    self.assertEqual(x[scope][kind][label]["markers"],0)
                    self.assertIsNone(x[scope][kind][label]["weighted_tps"])
        self.assertEqual(x["controlled_comparison"],"NOT_ESTABLISHED")
        self.assertEqual(assess(r,"qwen4")["speculation_counter_observations"],x)
