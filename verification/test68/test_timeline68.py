import unittest
from timeline68 import Timeline,BINS
from test_field68 import START,end
from field68 import summarize
graph='Q4R_GRAPH63R6 graph=37 sample=7 first_rows=1 experts=0 tick_us=358'
sample='Q4R_GPU62 first_rows=1 nodes=56 sample=7 invalid=0 limited=0 marker_us=0.36 '+ ' '.join(
        k+'_us='+('12.00' if k=='head' else '3.00' if k=='moe' else '0.00') for k in BINS
        )+' w1_us=1.00 w2_us=2.00 span_us=15.00'
window='Q4R_SPAN63R6 phase=draft req=1 round=1 rows=3 begin_us=350 end_us=365 status=0'
chain='Q4R_CHAIN67 req=1 round=1 requested=3 prefix=1 tail=2 kept=2 origin=1 match=16 through_us=123'

class TimelineCases(unittest.TestCase):
    def test_link(self):
        out=summarize(START+[graph,sample,window,chain]+end())['timeline']
        self.assertEqual(out['sampled_graphs']['tg_draft']['sampled_share_pct']['head'],80.)
        self.assertEqual(out['host_windows']['tg_draft']['median_us'],15)
        self.assertEqual(out['mixed_rounds'][0]['us_per_step'],41.)
        self.assertEqual(out['mixed_rounds'][0]['kept'],1)
        self.assertFalse(out['skips'])
    def test_cost(self):
        gate='Q4R_GATE68 split=0 head=1 pure=1 mtp_only=1 owner=1 dual=0 draft=1 synth=0 single=0 offload=1 bounds=1 overrides=1 table=1 copy=1'
        cost='Q4R_ROUND68 req=1 route=long width=3 rounds=5 kept=10 zero=1 full=3 us=1500'
        r=summarize(START+[gate,cost]+end())
        self.assertEqual(r['verified_rounds'][0]['us_per_verified_step'],100.)
        self.assertEqual(r['notices']['gate_single'],1)
        self.assertEqual(r['per_request'][0]['processed'],4096)
        for row in (cost.replace('kept=10','kept=12'),cost.replace('long','secret'),cost.replace('width=3','width=0')):
            self.assertTrue(summarize(START+[row]+end())['invalid'])
    def test_field62_costs(self):
        # Published aggregate from the prior reference test.
        from field68 import rates
        row=dict(gen=2827,verifies=1321,tg_us=91021545)
        r=rates([row]+[dict(gen=1,verifies=0,tg_us=0)]*6)
        self.assertAlmostEqual(r['steps_per_verification'],2826/1321,places=5)
        self.assertAlmostEqual(r['ms_per_verification'],68.904,places=3)
        self.assertAlmostEqual(r['tg_tps'],31.05,places=2)
        self.assertIsNone(rates([dict(gen=2,verifies=0,tg_us=100)])['steps_per_verification'])
        lines=end()
        lines[-1]+=' verifies=32'
        self.assertEqual(summarize(START+lines)['per_request'][0]['verification_rounds'],32)

    def test_load(self):
        memory='Q4R_MEMORY63 phase=3 rows=2048 host_free_mib=12450 commit_free_mib=-1 hip_free_mib=1200 local_budget_mib=80000 local_used_mib=74000'
        limit='Q4R_LIMIT64 req=1 entries=4096 text=4096 media=0 task_tokens=4096 capacity=262144 split=1 ubatch=2048'
        width='Q4R_WIDTH66 req=1 eligible=1 media=0 sampled=1 seeded=0'
        r=summarize(START+[memory,memory.replace('74000','81000'),width,limit]+end())
        self.assertEqual(r['memory'][0]['headroom_mib'],-1000)
        self.assertNotIn('commit_free_mib',r['memory'][0])
        self.assertEqual(r['notices']['local_budget_exceeded'],1)
        self.assertEqual(r['widths']['eligible'],1)
        self.assertEqual(r['per_request'][0]['limits']['ubatch'],2048)
    def test_exclude(self):
        for bad in ([window,window,graph,sample],[window,sample,sample,graph],
                    [graph,sample],[window,graph,sample.replace('15.00','18.00')],
                    [window,graph,sample.replace('limited=0','limited=1')],
                    [window.replace('status=0','status=1'),graph,sample],
                    [window,graph,sample.replace('first_rows=1','first_rows=2')]):
            out=summarize(START+bad+end())['timeline']
            self.assertFalse(out['sampled_graphs'])
            self.assertTrue(out['skips'])
        self.assertFalse(summarize(START+[window,graph,sample]+end(cancelled=1))['timeline']['sampled_graphs'])
if __name__=='__main__': unittest.main()
