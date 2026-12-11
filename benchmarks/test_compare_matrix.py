import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from compare_matrix import compare, screen_200k_decode
from run_matrix import PROFILE_ID, MATRIX_SCHEMA, child_env
from direct_bench import sampling_settings


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.a, self.b = self.root / "a", self.root / "b"
        self.a.mkdir()
        self.b.mkdir()

    def fixture(self, path, *, ms=20, output="same", prompt="prompt", profile=False,
                engine="engine", corpus="corpus", mode="off", head="head", sampling="greedy", seed=42, suffix="suffix", divergent=False,
                context=8192):
        report = {"schema": 3, "mode": "raw_completion_" + sampling + "_cold",
                  "sampling_profile":sampling, "seed":seed, "suffix_sha256":suffix,
                  "model_identity_declared": "model", "engine_identity_declared": engine,
                  "context_window_declared": 262144, "mtp_mode_declared": mode,
                  "sampling_requested": sampling_settings(sampling,2,seed), "rows": []}
        for i in range(3):
            report["rows"].append({"prompt_tokens": context, "repeat": i, "output_tokens": 2,
                                   "timings": {"cache_n": 0, "prompt_n": context, "predicted_n": 2,
                                               "predicted_ms": ms, "prompt_ms": 100},
                                   "request_seconds": 1, "prompt_token_hash": prompt,
                                   "output_token_hash": output + str(i) if divergent else output,
                                   "speculation": {"drafted": 0 if mode == "off" else 3, "accepted": 0 if mode == "off" else 1}})
        if mode!="off":
            for row in report["rows"]:
                row["timings"].update(draft_n=3,draft_n_accepted=1)
        payload = json.dumps(report).encode()
        (path / f"{mode}.json").write_bytes(payload)
        manifest = {"schema": MATRIX_SCHEMA, "launch_profile": PROFILE_ID, "state": "CLIENT_PASS_REVIEW_LOGS", "phase": "baseline",
                    "profile": profile, "engine_id": engine, "model_id": "model", "head_id": head, "dflash_head_id": None,
                    "corpus_sha256": corpus, "suffix_sha256":suffix, "sampling_profile":sampling, "seed":seed,
                    "contexts": [context], "batch": 2048, "ubatch": 512,
                    "repeats": 3, "output_tokens": 2, "context_window": 262144,
                    "target_kv": "q8_0/q8_0", "draft_kv": "f16/f16", "loader": "none/on-direct",
                    "runs": {mode: {"state": "CLIENT_PASS_REVIEW_LOGS", "controls": child_env({}, "baseline", mode)[1],
                                    "report_sha256": hashlib.sha256(payload).hexdigest()}}}
        (path / "matrix.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_native_kernel_comparison_requires_hashed_dispatch_and_rejects_check_mode(self):
        self.fixture(self.a)
        self.fixture(self.b)
        path=self.b/"matrix.json"
        m=json.loads(path.read_text(encoding="utf-8"))
        m["phase"]="qsa-direct-prefill"
        m["runs"]["off"]["controls"]=child_env({},m["phase"],"off")[1]
        support=self.b/"off.support.json"
        payload=json.dumps({"schema":1,"marker_counts":{}}).encode()
        support.write_bytes(payload)
        m["runs"]["off"]["support_sha256"]=hashlib.sha256(payload).hexdigest()
        path.write_text(json.dumps(m),encoding="utf-8")
        with self.assertRaises(ValueError):
            compare(self.a,self.b,"off","off")
        payload=json.dumps({"schema":1,"marker_counts":{"qsa.direct_prefill":1}}).encode()
        support.write_bytes(payload)
        with self.assertRaises(ValueError):
            compare(self.a,self.b,"off","off")
        m["runs"]["off"]["support_sha256"]=hashlib.sha256(payload).hexdigest()
        path.write_text(json.dumps(m),encoding="utf-8")
        self.assertEqual(compare(self.a,self.b,"off","off")["state"],"DIAGNOSTIC_COMPARISON_ONLY")
        m["phase"]="qsa-direct-prefill-check"
        m["runs"]["off"]["controls"]=child_env({},m["phase"],"off")[1]
        path.write_text(json.dumps(m),encoding="utf-8")
        with self.assertRaises(ValueError):
            compare(self.a,self.b,"off","off")

    def test_comparison(self):
        self.fixture(self.a)
        self.fixture(self.b, ms=10)
        row = compare(self.a,self.b,"off","off")["contexts"][0]
        self.assertEqual(row["speedup_decode"], 2)
        self.assertEqual(row["a"]["median_decode_tps"],50)
        self.assertEqual(row["b"]["median_decode_tps"],100)
        self.assertTrue(row["greedy_output_hash_match_all"])

    def test_embedded_mtp_comparison_binds_header_and_source(self):
        self.fixture(self.a, ms=25, context=200000, head=None)
        self.fixture(self.b, ms=20, context=200000, head=None, mode="fixed2")
        for directory,mode in ((self.a,"off"),(self.b,"fixed2")):
            path=directory/"matrix.json"
            m=json.loads(path.read_text(encoding="utf-8"))
            m["mtp_source"]="embedded"
            m["model_header_preflight"]={"model":{"nextn_layers":1}}
            m["runs"][mode]["proposer_source"]="off" if mode=="off" else "embedded"
            m["runtime_identity"]=dict(schema=1,state="LOCAL_RUNTIME_MATCHES_MANIFEST",
                test_id="Test17",files=300,bytes=1000000,manifest_sha256="a"*64,runtime_sha256="b"*64)
            if mode!="off":
                support=json.dumps({"schema":1,"marker_counts":{}}).encode()
                (directory/(mode+".support.json")).write_bytes(support)
                m["runs"][mode]["support_sha256"]=hashlib.sha256(support).hexdigest()
            path.write_text(json.dumps(m),encoding="utf-8")
        result=compare(self.a,self.b,"off","fixed2")
        self.assertEqual(result["mtp_source"],"embedded")
        self.assertEqual(screen_200k_decode(result,"speculation")["state"],"MEANINGFUL_DECODE_GAIN_OBSERVED")
        path=self.b/"matrix.json"
        m=json.loads(path.read_text(encoding="utf-8"))
        m["runs"]["fixed2"]["proposer_source"]="sidecar"
        path.write_text(json.dumps(m),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"proposer source"):
            compare(self.a,self.b,"off","fixed2")
        m["runs"]["fixed2"]["proposer_source"]="embedded"
        m["model_header_preflight"]["model"]["nextn_layers"]=0
        path.write_text(json.dumps(m),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"embedded MTP header"):
            compare(self.a,self.b,"off","fixed2")

    def test_embedded_auto_requires_test18_and_unchanged_strict_profile_evidence(self):
        from embedded_auto_fixture import profile_support
        self.fixture(self.a,ms=25,context=200000,head=None)
        self.fixture(self.b,ms=20,context=200000,head=None,mode="fixed2")
        for directory,mode in ((self.a,"off"),(self.b,"fixed2")):
            path=directory/"matrix.json"
            m=json.loads(path.read_text(encoding="utf-8"))
            m.update(mtp_source="embedded",model_header_preflight={"model":{"nextn_layers":1}},phase="auto-profile-lowbit",
                     runtime_identity=dict(schema=1,state="LOCAL_RUNTIME_MATCHES_MANIFEST",test_id="Test18",files=300,bytes=1000000,
                                           manifest_sha256="a"*64,runtime_sha256="b"*64))
            run=m["runs"][mode]
            run["proposer_source"]="off" if mode=="off" else "embedded"
            run["controls"]=child_env({},m["phase"],mode)[1]
            payload=json.dumps(profile_support(mode)).encode()
            (directory/(mode+".support.json")).write_bytes(payload)
            run["support_sha256"]=hashlib.sha256(payload).hexdigest()
            path.write_text(json.dumps(m),encoding="utf-8")
        self.assertEqual(compare(self.a,self.b,"off","fixed2")["mtp_source"],"embedded")
        path=self.b/"matrix.json";m=json.loads(path.read_text(encoding="utf-8"))
        m["runtime_identity"]["test_id"]="Test17"
        path.write_text(json.dumps(m),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"Test18 runtime"):compare(self.a,self.b,"off","fixed2")
        m["runtime_identity"]["test_id"]="Test18"
        support=profile_support("fixed2")
        support["last_shapes"]["perf.auto"]["mtp"]=0
        payload=json.dumps(support).encode()
        (self.b/"fixed2.support.json").write_bytes(payload)
        m["runs"]["fixed2"]["support_sha256"]=hashlib.sha256(payload).hexdigest()
        path.write_text(json.dumps(m),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"drafter profile"):compare(self.a,self.b,"off","fixed2")

    def test_multifactor_screen_is_descriptive_and_intent_is_checked(self):
        self.fixture(self.a, ms=25, context=200000, engine="a")
        self.fixture(self.b, ms=10, context=200000, engine="b", mode="fixed2")
        for directory in (self.a,self.b):
            path=directory/"matrix.json"
            m=json.loads(path.read_text(encoding="utf-8"))
            m["runtime_identity"]=dict(schema=1,state="LOCAL_RUNTIME_MATCHES_MANIFEST",
                test_id="Test17",files=300,bytes=1000000,manifest_sha256="a"*64,runtime_sha256="b"*64)
            if directory==self.b:
                m["phase"]="qsa-strip256"
                m["runs"]["fixed2"]["controls"]=child_env({},m["phase"],"fixed2")[1]
            path.write_text(json.dumps(m),encoding="utf-8")
        result=compare(self.a,self.b,"off","fixed2",allow_engine_change=True)
        self.assertEqual(result["changed_factors"],["engine","phase","speculation"])
        self.assertEqual(screen_200k_decode(result,"combined")["state"],"MULTIFACTOR_OR_REPEAT_OBSERVATION_ONLY")
        with self.assertRaisesRegex(ValueError,"intent"):
            screen_200k_decode(result,"engine")

    def test_topk_timing_gain_does_not_establish_actual_device_tie_activation(self):
        self.fixture(self.a,ms=25,context=200000)
        self.fixture(self.b,ms=10,context=200000)
        for directory in (self.a,self.b):
            path=directory/"matrix.json"
            m=json.loads(path.read_text(encoding="utf-8"))
            m["runtime_identity"]=dict(schema=1,state="LOCAL_RUNTIME_MATCHES_MANIFEST",
                test_id="Test17",files=300,bytes=1000000,manifest_sha256="a"*64,runtime_sha256="b"*64)
            if directory==self.b:
                m["phase"]="topk-tie-scan"
                m["runs"]["off"]["controls"]=child_env({},m["phase"],"off")[1]
                support=json.dumps({"schema":1,"marker_counts":{"topk.tie_dispatch.1":1}}).encode()
                (directory/"off.support.json").write_bytes(support)
                m["runs"]["off"]["support_sha256"]=hashlib.sha256(support).hexdigest()
            path.write_text(json.dumps(m),encoding="utf-8")
        result=compare(self.a,self.b,"off","off")
        self.assertEqual(result["gain_attribution"]["topk_tie_activation"],"HOST_ADMISSION_ONLY")
        self.assertEqual(result["gain_attribution"]["device_kernel_gain"],"NOT_ESTABLISHED")
        screen=screen_200k_decode(result,"phase")
        self.assertEqual(screen["state"],"TOPK_CANDIDATE_GAIN_ONLY")
        self.assertTrue(screen["candidate_median_meets_target"])
        # A profile-level result is not proof of any individual feature gain.
        result["gain_attribution"].update(topk_tie_activation="NOT_REQUESTED",automatic_profile_present=True)
        self.assertEqual(screen_200k_decode(result,"phase")["state"],"PROFILE_BUNDLE_GAIN_ONLY")

    def test_exact_200k_screen_needs_runtime_parity_gain_and_repeat_separation(self):
        self.fixture(self.a, ms=25, context=200000)
        self.fixture(self.b, ms=20, context=200000, mode="fixed2")
        result = compare(self.a, self.b, "off", "fixed2")
        self.assertEqual(screen_200k_decode(result)["state"], "INSUFFICIENT_EVIDENCE")
        runtime = {"schema": 1, "state": "LOCAL_RUNTIME_MATCHES_MANIFEST", "test_id": "Test16",
                   "files": 300, "bytes": 1000000, "manifest_sha256": "a" * 64, "runtime_sha256": "b" * 64}
        for directory in (self.a, self.b):
            path = directory / "matrix.json"
            manifest = json.loads(path.read_text(encoding="utf-8"))
            manifest["runtime_identity"] = runtime
            path.write_text(json.dumps(manifest), encoding="utf-8")
        result = compare(self.a, self.b, "off", "fixed2")
        screen = screen_200k_decode(result)
        self.assertEqual(screen["state"], "MEANINGFUL_DECODE_GAIN_OBSERVED")
        self.assertTrue(screen["candidate_median_meets_target"])
        row = result["contexts"][0]
        row["b"]["min_decode_tps"] = row["a"]["max_decode_tps"]
        self.assertEqual(screen_200k_decode(result)["state"], "REPEAT_RANGES_OVERLAP")
        row["speedup_decode"] = 1.09
        self.assertEqual(screen_200k_decode(result)["state"], "BELOW_MEANINGFUL_GAIN")
        row["greedy_output_hash_match_all"] = False
        self.assertEqual(screen_200k_decode(result)["state"], "GREEDY_OUTPUT_MATCH_REQUIRED")
        row["repeats"] = 2
        self.assertEqual(screen_200k_decode(result)["state"], "INSUFFICIENT_EVIDENCE")
        row["context"] = 8192
        with self.assertRaisesRegex(ValueError, "200000-token context"):
            screen_200k_decode(result)

    def test_legacy_recompute_and_inconsistent_draft_rejected(self):
        self.fixture(self.a,mode="fixed2")
        self.fixture(self.b,mode="fixed2")
        result=compare(self.a,self.b,"fixed2","fixed2")
        self.assertEqual(result["decode_rate_basis"],"pinned_server_gen_steps_exclude_first")
        path=self.b/"fixed2.json";r=json.loads(path.read_text())
        r["rows"][0]["speculation"]["accepted"]=2
        payload=json.dumps(r).encode();path.write_bytes(payload)
        manifest=self.b/"matrix.json";m=json.loads(manifest.read_text())
        m["runs"]["fixed2"]["report_sha256"]=hashlib.sha256(payload).hexdigest()
        manifest.write_text(json.dumps(m))
        with self.assertRaises(ValueError):compare(self.a,self.b,"fixed2","fixed2")

    def test_output_mismatch_not_promoted(self):
        self.fixture(self.a)
        self.fixture(self.b, output="different")
        row = compare(self.a,self.b,"off","off")["contexts"][0]
        self.assertEqual(row["state"], "OUTPUT_DIVERGENCE_REVIEW_REQUIRED")

    def test_uncontrolled_differences(self):
        self.fixture(self.a)
        for kwargs in ({"prompt":"different"},{"corpus":"different"},{"profile":True},{"engine":"other"}):
            self.fixture(self.b, **kwargs)
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                compare(self.a,self.b,"off","off")

    def test_runtime_identity_change_is_explicit(self):
        self.fixture(self.a);self.fixture(self.b)
        a=self.a/"matrix.json";b=self.b/"matrix.json"
        ma=json.loads(a.read_text());mb=json.loads(b.read_text())
        ma["runtime_identity"]=dict(schema=1,state="LOCAL_RUNTIME_MATCHES_MANIFEST",test_id="Test16",files=300,bytes=1000000,manifest_sha256="a"*64,runtime_sha256="a"*64)
        a.write_text(json.dumps(ma))
        with self.assertRaises(ValueError):compare(self.a,self.b,"off","off",True)
        mb["runtime_identity"]=dict(ma["runtime_identity"],runtime_sha256="b"*64)
        b.write_text(json.dumps(mb))
        with self.assertRaises(ValueError):compare(self.a,self.b,"off","off")
        self.assertTrue(compare(self.a,self.b,"off","off",True)["runtime_identity_recorded_both"])
    def test_explicit_engine_change(self):
        self.fixture(self.a)
        self.fixture(self.b, engine="other")
        self.assertEqual(compare(self.a,self.b,"off","off",True)["state"], "DIAGNOSTIC_COMPARISON_ONLY")

    def test_legacy_or_control_drift(self):
        self.fixture(self.a)
        self.fixture(self.b)
        path = self.b / "matrix.json"
        m = json.loads(path.read_text(encoding="utf-8"))
        m["schema"] = 1
        path.write_text(json.dumps(m), encoding="utf-8")
        with self.assertRaises(ValueError):
            compare(self.a,self.b,"off","off")
        m["schema"] = MATRIX_SCHEMA
        m["runs"]["off"]["controls"]["LLAMA_QSA_DECODE_GATHER"] = "0"
        path.write_text(json.dumps(m), encoding="utf-8")
        with self.assertRaises(ValueError):
            compare(self.a,self.b,"off","off")

    def test_explicit_head_ab(self):
        self.fixture(self.a, mode="fixed3", head="old")
        self.fixture(self.b, mode="fixed3", head="new")
        with self.assertRaises(ValueError):
            compare(self.a,self.b,"fixed3","fixed3")
        result = compare(self.a,self.b,"fixed3","fixed3",allow_head_change=True)
        self.assertTrue(result["head_change_intentional"])
        self.assertEqual(result["a"]["head_id"], "old")
        self.assertEqual(result["b"]["head_id"], "new")
        self.fixture(self.b, mode="fixed3", head="new", engine="other")
        with self.assertRaises(ValueError):
            compare(self.a,self.b,"fixed3","fixed3",allow_head_change=True)
        self.fixture(self.a, mode="off", head="old")
        self.fixture(self.b, mode="off", head="new")
        with self.assertRaises(ValueError):
            compare(self.a,self.b,"off","off",allow_head_change=True)

    def test_dflash_requires_verified_feature_and_identity(self):
        self.fixture(self.a, mode="dflash7")
        p = self.a / "matrix.json"
        m = json.loads(p.read_text(encoding="utf-8"))
        m["dflash_head_id"] = "df"
        s = json.dumps({"schema":1,"dflash2_mixed_observed":True}).encode()
        (self.a/"dflash7.support.json").write_bytes(s)
        m["runs"]["dflash7"]["support_sha256"] = hashlib.sha256(s).hexdigest()
        p.write_text(json.dumps(m), encoding="utf-8")
        self.fixture(self.b, mode="fixed4")
        q = self.b / "matrix.json"
        b = json.loads(q.read_text(encoding="utf-8"))
        with self.assertRaises(ValueError):
            compare(self.a,self.b,"dflash7","fixed4")
        b["dflash_head_id"] = "df"
        q.write_text(json.dumps(b),encoding="utf-8")
        self.assertTrue(compare(self.a,self.b,"dflash7","fixed4")["contexts"][0]["greedy_output_hash_match_all"])
        (self.a/"dflash7.support.json").write_text("{}")
        with self.assertRaises(ValueError):
            compare(self.a,self.b,"dflash7","fixed4")

    def test_dual_comparison_requires_both_identities_and_committed_owners(self):
        self.fixture(self.a,mode="dualadaptive")
        self.fixture(self.b,mode="fixed4")
        a=self.a/"matrix.json";b=self.b/"matrix.json"
        ma=json.loads(a.read_text());mb=json.loads(b.read_text())
        ma["dflash_head_id"]=mb["dflash_head_id"]="df"
        b.write_text(json.dumps(mb))
        p=self.a/"dualadaptive.support.json"
        s={"schema":1,"dflash2_mixed_observed":True,"marker_counts":{
            "dual.ready":1,"dual.owner0":1,"dual.owner1.proposed":1,"dual.owner2.proposed":1}}
        p.write_text(json.dumps(s))
        ma["runs"]["dualadaptive"]["support_sha256"]=hashlib.sha256(p.read_bytes()).hexdigest()
        a.write_text(json.dumps(ma))
        self.assertTrue(compare(self.a,self.b,"dualadaptive","fixed4")["contexts"][0]["greedy_output_hash_match_all"])
        del s["marker_counts"]["dual.owner2.proposed"]
        p.write_text(json.dumps(s))
        ma["runs"]["dualadaptive"]["support_sha256"]=hashlib.sha256(p.read_bytes()).hexdigest()
        a.write_text(json.dumps(ma))
        with self.assertRaises(ValueError):compare(self.a,self.b,"dualadaptive","fixed4")

    def test_sampled_comparison_and_replay(self):
        self.fixture(self.a,sampling="sampled",output="a")
        self.fixture(self.b,sampling="sampled",output="b")
        r = compare(self.a,self.b,"off","off")["contexts"][0]
        self.assertIsNone(r["greedy_output_hash_match_all"])
        self.assertTrue(r["same_seed_repeat_match_a"])
        self.assertFalse(r["cross_cell_hash_match_all"])
        self.assertEqual(r["state"],"SAMPLED_COMPARISON_REVIEW_REQUIRED")
        self.fixture(self.b,sampling="sampled",divergent=True)
        self.assertEqual(compare(self.a,self.b,"off","off")["contexts"][0]["state"],
                         "SAMPLED_REPLAY_DIVERGENCE_REVIEW_REQUIRED")
        for kwargs in ({"sampling":"greedy"},{"sampling":"sampled","seed":123},
                       {"sampling":"sampled","suffix":"different"}):
            self.fixture(self.b,**kwargs)
            with self.assertRaises(ValueError):
                compare(self.a,self.b,"off","off")

    def test_modified_report(self):
        self.fixture(self.a)
        self.fixture(self.b)
        (self.b / "off.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(ValueError):
            compare(self.a,self.b,"off","off")


if __name__ == "__main__":
    unittest.main()
