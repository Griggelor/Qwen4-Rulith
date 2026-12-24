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
