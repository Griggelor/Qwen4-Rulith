import copy,unittest
from cache_trajectory import trajectory
from compare_cache_trajectory import compare,identity,validate
from direct_bench import sampling_settings,DECODE_RATE_BASIS
from run_matrix import child_env,ENGINE_FILES
from cache_smoke import prefix_length
from test_cache_smoke import response

def fixture():
    previous=[]
    def request(prompt,cache):
        nonlocal previous
        cached=prefix_length(previous,prompt) if cache else 0
        out=[9001,9002]
        previous=prompt+out
        return response(prompt,cached,out),1.
    n,s,o=1024,16,2
    t=trajectory(list(range(n)),[list(range(2000+i*s,2000+(i+1)*s)) for i in range(4)],o,"off",request)
    files={k:{"bytes":i+1,"sha256":"a"*64} for i,k in enumerate(ENGINE_FILES)}
    shards=[{"bytes":100,"sha256":"b"*64}]
    return dict(schema=1,state=t["summary"]["state"],decode_rate_basis=DECODE_RATE_BASIS,
        phase="baseline",mode="off",engine_files=files,engine_id=identity(list(files.values())),
        model_shards=shards,model_id=identity(shards),head_id=None,head_shards=[],corpus_sha256="c"*64,
        initial_context=n,segment_tokens=s,output_tokens=o,seed=42,batch=2048,ubatch=2048,
        context_window=262144,target_kv="q8_0/q8_0",draft_kv="f16/f16",loader="none/on-direct",
        controls=child_env({},"baseline","off")[1],sampling=dict(sampling_settings("greedy",o,42),n_cache_reuse=0),
        runtime_identity=dict(schema=1,state="LOCAL_RUNTIME_MATCHES_MANIFEST",test_id="Test16",
            manifest_sha256="d"*64,runtime_sha256="e"*64,files=4,bytes=100),
        support=dict(schema=1,marker_counts={},log_input=dict(ingestion_no_observed_line_loss=True,encoding="utf8_assumed",lines_seen=1,lines_yielded=1,overlong_lines=0,invalid_text_lines=0,unterminated_final_line=False)),
        **{k:t[k] for k in ("rows","summary","edit_position","compact_removed_tokens")})

class CacheComparisonTests(unittest.TestCase):
    def test_explicit_same_engine_embedded_speculation_trajectory(self):
        a=fixture()
        a.update(mtp_source="embedded",proposer_source="off",header_preflight={"model":{"nextn_layers":1}})
        b=copy.deepcopy(a)
        b.update(mode="fixed2",proposer_source="embedded",controls=child_env({},"baseline","fixed2")[1])
        from direct_bench import validate_speculation
        for row in b["rows"]:
            row["speculation"]=validate_speculation({"draft_n":2,"draft_n_accepted":1},"fixed2")
        with self.assertRaises(ValueError):compare(a,b)
        result=compare(a,b,allow_mode_change=True)
        self.assertTrue(result["mode_changed"])
        self.assertEqual(result["mtp_source"],"embedded")
        self.assertTrue(all(r["comparable"] for r in result["rows"]))
        with self.assertRaises(ValueError):compare(a,b,allow_engine_change=True,allow_mode_change=True)
        b["rows"][1]["output_token_hash"]="f"*64
        # Divergence must be represented consistently in a completed report.
        from cache_trajectory import summarize_pairs
        b["summary"]=summarize_pairs(b["rows"])
        b["state"]=b["summary"]["state"]
        result=compare(a,b,allow_mode_change=True)
        self.assertFalse(result["rows"][2]["comparable"])
        b["header_preflight"]["model"]["nextn_layers"]=2
        with self.assertRaises(ValueError):compare(a,b,allow_mode_change=True)

    def test_embedded_auto_trajectory_same_phase_and_native_evidence(self):
        from embedded_auto_fixture import profile_support
        from direct_bench import validate_speculation
        a=fixture()
        a.update(phase="auto-profile-lowbit",mtp_source="embedded",proposer_source="off",
                 header_preflight={"model":{"nextn_layers":1}},controls=child_env({},"auto-profile-lowbit","off")[1])
        a["runtime_identity"]["test_id"]="Test18"
        ingestion=a["support"]["log_input"]
        a["support"]=dict(profile_support("off"),log_input=ingestion)
        b=copy.deepcopy(a)
        b.update(mode="fixed2",proposer_source="embedded",controls=child_env({},"auto-profile-lowbit","fixed2")[1],
                 support=dict(profile_support("fixed2"),log_input=ingestion))
        for row in b["rows"]:
            row["speculation"]=validate_speculation({"draft_n":2,"draft_n_accepted":1},"fixed2")
        self.assertTrue(compare(a,b,allow_mode_change=True)["mode_changed"])
        older=copy.deepcopy(b);older["runtime_identity"]["test_id"]="Test17"
        with self.assertRaisesRegex(ValueError,"Test18 runtime"):compare(a,older,allow_mode_change=True)
        invalid=copy.deepcopy(b);invalid["support"]["last_shapes"]["perf.auto"]["mtp"]=0
        with self.assertRaisesRegex(ValueError,"drafter profile"):compare(a,invalid,allow_mode_change=True)

    def test_matched_and_recomputed(self):
        a=fixture();b=copy.deepcopy(a)
        b["rows"][1]["decode_ms"]/=2;b["rows"][1]["decode_tps"]*=2
        result=compare(a,b)
        self.assertEqual(result["state"],"MATCHED_TRAJECTORY_REVIEW_REQUIRED")
        self.assertEqual(result["rows"][1]["warm_decode_ratio"],2)
        self.assertEqual(result["reuse_a"],1.)
    def test_divergence_stops_ratios(self):
        a=fixture();b=copy.deepcopy(a)
        b["rows"][1]["output_token_hash"]="f"*64
        b["rows"][6]["output_token_hash"]="f"*64
        result=compare(a,b)
        self.assertEqual(result["state"],"DIVERGENCE_REVIEW_REQUIRED")
        self.assertTrue(result["rows"][0]["comparable"])
        for row in result["rows"][1:]:
            self.assertFalse(row["comparable"]);self.assertNotIn("warm_decode_ratio",row)
    def test_uncontrolled_and_incomplete(self):
        a=fixture()
        for key,value in (("state","INCOMPLETE"),("corpus_sha256","e"*64),("engine_id","e"*64),
                          ("runtime_identity",None),("batch",4096),("controls",{})):
            b=copy.deepcopy(a);b[key]=value
            with self.assertRaises(ValueError):compare(a,b)
    def test_explicit_engine_change(self):
        a=fixture();b=copy.deepcopy(a)
        b["engine_files"][ENGINE_FILES[0]]["sha256"]="f"*64
        b["engine_id"]=identity([b["engine_files"][k] for k in ENGINE_FILES])
        b["runtime_identity"]["runtime_sha256"]="f"*64
        with self.assertRaises(ValueError):compare(a,b)
        self.assertTrue(compare(a,b,allow_engine_change=True)["engine_changed"])
    def test_invalid_cached_and_derived_values(self):
        a=fixture()
        for key,value in (("end_to_end_output_tps",999.),("max_unchanged_prefix",1),("speculation",{})):
            b=copy.deepcopy(a);b["rows"][0][key]=value
            with self.assertRaises((ValueError,KeyError)):validate(b)
    def test_partial_reuse_deficit(self):
        a=fixture();row=a["rows"][1];row["cached_tokens"]-=1;row["processed_tokens"]+=1
        s=validate(a)
        self.assertEqual(s["post_initial_missing_prefix_tokens"],1)
        self.assertEqual(s["prefix_reuse_state"],"PARTIAL_OR_MIXED_REUSE")
        self.assertEqual(s["pairs"][1]["prefix_reuse_state"],"PARTIAL_KNOWN_PREFIX")
        self.assertLess(s["post_initial_reused_prefix_fraction"],1.)

    def test_reject_inflated_known_prefix_bound(self):
        a=fixture()
        for index in (1,2,4):
            b=copy.deepcopy(a)
            b["rows"][index]["max_unchanged_prefix"]+=1
            with self.assertRaises(ValueError):validate(b)
        b=copy.deepcopy(a)
        b["rows"][3]["max_unchanged_prefix"]=0
        b["rows"][3]["cached_tokens"]=0
        b["rows"][3]["processed_tokens"]=b["rows"][3]["prompt_tokens"]
        with self.assertRaises(ValueError):validate(b)
