import unittest
from flashnext_short_reuse import select_tails,validate_tail,require_short_dispatch,compare
from support_report import summarize
from run_matrix import child_env
from test_lowbit_paths import LD,LOW,LC

class ShortReuseTests(unittest.TestCase):
    def test_select_distinct_real_tails(self):
        self.assertEqual(select_tails([10,11,1,2,1,3,4,5,6,7],2,2,2,{1}),[[4,5],[6,7]])
        with self.assertRaises(ValueError):select_tails([10,11,1,2],2,2,1,{1})
    def fixture(self):
        return dict(truncated=False,tokens_evaluated=8194,tokens_predicted=2,stop_type="limit",
                    tokens=[123,234],timings=dict(cache_n=8192,prompt_n=2,predicted_n=2,prompt_ms=10.,predicted_ms=5.))
    def test_exact_cache_and_width(self):
        r=self.fixture()
        row=validate_tail(r,8192,2,2,.1)
        self.assertEqual(row["prompt_ms"],10.)
        for k,v in (("cache_n",8191),("prompt_n",3),("prompt_ms",0),("draft_n",2)):
            r=self.fixture();r["timings"][k]=v
            with self.assertRaises(ValueError):validate_tail(r,8192,2,2,.1)
    def test_actual_short_dispatch(self):
        require_short_dispatch(summarize([LD,LOW]),"flash-lowbit-reuse",2)
        require_short_dispatch(summarize([LD,LOW,LC]),"flash-lowbit-reuse-check",2)
        for lines,p,w in (([LD,LOW],"flash-lowbit-reuse",3),([LD,LOW],"baseline",2),([LD],"flash-lowbit-reuse",2)):
            with self.assertRaises(ValueError):require_short_dispatch(summarize(lines),p,w)
    def test_compare_rejects_different_cache_and_parity_only(self):
        row=validate_tail(self.fixture(),8192,2,2,.1)
        row.update(repeat=0,tail_token_hash="a"*64)
        def report(phase,lines):
            return dict(schema=1,state="CLIENT_PASS_REVIEW_LOGS",phase=phase,context=8192,tail=2,
                        output_tokens=2,repeats=1,engine_id="b"*64,model_id="c"*64,
                        model_header={},corpus_sha256="d"*64,prefix_token_hash="e"*64,batch=2048,ubatch=2048,
                        seed=42,target_kv="q8_0/q8_0",loader="none/on-direct",rows=[dict(row)],
                        controls=child_env({},phase,"off")[1],support=summarize(lines))
        a,b=report("baseline",[]),report("flash-lowbit-reuse",[LD,LOW])
        self.assertEqual(compare(a,b)["prefill_speedup"],1.)
        self.assertTrue(compare(a,b)["greedy_token_hashes_match"])
        b["rows"][0]["cache_n"]=8191
        with self.assertRaises(ValueError):compare(a,b)
        b=report("flash-lowbit-reuse-check",[LD,LOW,LC])
        with self.assertRaises(ValueError):compare(a,b)

if __name__=="__main__":unittest.main()
