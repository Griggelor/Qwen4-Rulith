import copy,json,unittest
from cache_trajectory import trajectory,summarize_pairs,STEPS
from cache_smoke import prefix_length
from test_cache_smoke import response

class CacheTrajectoryTests(unittest.TestCase):
    def simulate(self,*,reuse=True,divergence=False,unsafe=False):
        calls=[];previous=[]
        def request(prompt,cache):
            nonlocal previous
            i=len(calls)
            cached=prefix_length(previous,prompt) if cache and reuse else 0
            if unsafe and i==2:cached=len(prompt)
            out=[999,1000] if not (divergence and i==7) else [2000,2001]
            previous=prompt+out;calls.append((prompt,cache))
            return response(prompt,cached,out),1.
        report=trajectory(list(range(128)),[[200,201],[202,203],[204,205],[206,207]],2,"off",request,window=1024)
        return report,calls
    def test_embedded_trajectory_source_is_explicit(self):
        from types import SimpleNamespace
        from cache_trajectory import trajectory_mtp_source
        args=SimpleNamespace(mtp_source="embedded",head=None,mode="fixed2",phase="baseline")
        self.assertEqual(trajectory_mtp_source(args),"embedded")
        args.mode="off"
        self.assertEqual(trajectory_mtp_source(args),"embedded")
        for changed in ({"head":"sidecar.gguf"},{"mode":"adaptive"},{"phase":"auto-profile-integer"}):
            with self.assertRaises(ValueError):trajectory_mtp_source(SimpleNamespace(**(vars(args)|changed)))
        args.phase="auto-profile-lowbit"
        self.assertEqual(trajectory_mtp_source(args),"embedded")
        args.mode="fixed2";args.mtp_source="sidecar"
        with self.assertRaises(ValueError):trajectory_mtp_source(args)

    def test_exact_uninterrupted_warm_then_cold(self):
        r,calls=self.simulate()
        self.assertEqual([x[1] for x in calls],[False,True,True,True,True]+[False]*5)
        for i in range(5):self.assertEqual(calls[i][0],calls[i+5][0])
        self.assertEqual(calls[1][0][128:132],[999,1000,200,201])
        self.assertEqual(calls[2][0][115],202)
        self.assertEqual(calls[3][0][16:18],[204,205])
        self.assertEqual(r["compact_removed_tokens"],48)
        self.assertEqual(r["summary"]["state"],"GREEDY_MATCH_WITH_REUSE")
        self.assertEqual([x["cached"] for x in r["summary"]["pairs"]],[0,130,115,16,len(calls[3][0])+2])
        self.assertNotIn('"tokens":',json.dumps(r))
        self.assertEqual(r["rows"][0]["decode_tps"],100.)
    def test_no_reuse_divergence_and_unsafe_reuse(self):
        self.assertEqual(self.simulate(reuse=False)[0]["summary"]["state"],"CACHE_REUSE_INCOMPLETE")
        self.assertEqual(self.simulate(divergence=True)[0]["summary"]["state"],"OUTPUT_DIVERGENCE_REVIEW_REQUIRED")
        with self.assertRaises(ValueError):self.simulate(unsafe=True)
    def test_reject_incomplete_or_corrupt_replay(self):
        rows=self.simulate()[0]["rows"]
        with self.assertRaises(ValueError):summarize_pairs(rows[:-1])
        for key,value in (("prompt_token_hash","0"*64),("cached_tokens",1),("decode_tps",200.),("processed_tokens",0)):
            bad=copy.deepcopy(rows);bad[5][key]=value
            with self.assertRaises(ValueError):summarize_pairs(bad)
    def test_bound_and_real_replacement(self):
        def never(*args):self.fail("must reject before request")
        with self.assertRaises(ValueError):trajectory(list(range(128)),[[1]]*4,2,"off",never,window=128)
        with self.assertRaises(ValueError):trajectory(list(range(128)),[[1],[115],[1],[1]],2,"off",never)
