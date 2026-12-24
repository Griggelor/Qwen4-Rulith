"""Synthetic diagnostics. No user prompts, outputs or filenames."""
import json,unittest
from field70 import summarize
from test_field69 import START,SET,COPY,J,end
from test_timeline68 import sample
CFG='Q4R_TEST70 profile=Fast requested=1 base=0 active=1 media=1 observer=1 yield=1 d2=1 p1=1 gdp=1 wide=1 mmb=1 q6=-1'
MEDIA='Q4R_MEDIA70 req=1 projector=1 input=0 reused=0 cached_rows=0 new_rows=0 last=0 valid=1 observer=1 batch=2048 ubatch=2048'
Y='Q4R_YIELD70 req=1 enabled=1 mtp=22 choices=3 changed=2 weak=10 trimmed=2 declined=3 armed=2 windows=2 offered=10 kept=7 breaks=2'
Q='Q4R_DIST70 owner=strix path=compact check=1 rows=10 q=10 checked=10 deferred=0 continued=0'
H='Q4R_P170 rows=2048 path=mmb reason=fused mmb=3 enqueue=1 check=0 capture=1 calls=4'
G='Q4R_GRAPH63R6 graph=114 sample=9 first_rows=2048 experts=1 tick_us=91'
S='Q4R_SAMPLE70 graph=114 sample=9 first_rows=2048 mode=replay path=mmb count=4 raw_us=10.25'
RAW=sample.replace('sample=7','sample=9').replace('first_rows=1','first_rows=2048')
SPAN='Q4R_SPAN63R6 phase=target req=1 round=0 rows=2048 begin_us=12 end_us=99 status=0'
PREFIX=START+[SET,CFG]+COPY

def observed(*rows):
    return summarize(iter(PREFIX+list(rows)+end()))

class Cases(unittest.TestCase):
    def test_legacy_and_veto(self):
        self.assertEqual(summarize(START+[SET]+COPY+end())['status'],'INCOMPLETE')
        self.assertEqual(observed('Q4R_MISMATCH70 owner=retune path=compact equal=0')['status'],'INVALID')
        self.assertEqual(observed('Q4R_CHECK70 path=mmb rows=2048 equal=0 reference=1')['status'],'INVALID')
        self.assertEqual(observed(CFG)['status'],'INVALID')
        self.assertEqual(observed('Q4R_EMBED70 req=1 observer=1 reason=2 kind=30 header=1')['status'],'INVALID')
    def test_private(self):
        r=observed(MEDIA,Y,J,'Q4R_EMBED70 req=1 kind=39 reason=0 header=0 observer=1 private=example',
                   'untrusted content: example=123 Q4R_OPTION63 key=Q4R_GPU62 inherited=0 matched=1')
        self.assertEqual(r['status'],'OBSERVED')
        self.assertNotIn('example',json.dumps(r))
        self.assertEqual(r['test70']['requests'][0]['YIELD70']['kept'],7)
        self.assertEqual(r['dictionary']['combined_kept'],18)
    def test_snapshots_and_check(self):
        r=observed(Q,Q.replace('10','20'))
        self.assertEqual(r['test70']['proposal_snapshots'][0]['checked'],20)
        self.assertEqual(r['test70']['timing'],'exclude_check')
        self.assertEqual(observed(Q,Q.replace('10','1'))['status'],'INVALID')
        self.assertEqual(observed(Q.replace('checked=10','checked=11'))['status'],'INVALID')
        self.assertIn('no_optimized_proposals',observed(Q.replace('compact','fallback').replace('checked=10','checked=0'))['notices'])
    def test_markers_are_not_intervals(self):
        r=observed(H,S)
        self.assertEqual(r['test70']['sampled'],[])
        self.assertIn('unmatched_gpu_interval',r['notices'])
        r=observed(H,G,S,RAW,SPAN)
        self.assertEqual(r['test70']['sampled'][0]['intervals'],4)
        self.assertEqual(r['test70']['sampled'][0]['phase'],'pp_target')
        self.assertEqual(observed(H,G,S,RAW,SPAN,SPAN)['test70']['sampled'],[])
        self.assertEqual(observed(H,G,S,RAW.replace('limited=0','limited=1'),SPAN)['test70']['sampled'],[])
        self.assertEqual(observed(H,G,S,RAW)['test70']['sampled'],[])
        self.assertEqual(r['test70']['comparisons'],[])
        self.assertEqual(observed(H,G,S,S)['status'],'INVALID')
        check=H.replace('check=0','check=1')
        self.assertIn('missing_mmb_reference',observed(check)['notices'])
        self.assertNotIn('missing_mmb_reference',observed(check,'Q4R_CHECK70 path=mmb rows=2048 equal=1 reference=1')['notices'])
        self.assertNotIn('mmb_without_matching_sample',r['notices'])
    def test_media_and_window_invariants(self):
        for row in (Y.replace('kept=7','kept=11'),Y.replace('enabled=1','enabled=0'),
                    Y.replace('windows=2','windows=0'),MEDIA.replace('last=0','last=1'),
                    MEDIA.replace('input=0','input=1').replace('new_rows=0','new_rows=1').replace('last=0','last=1')):
            self.assertEqual(observed(row)['status'],'INVALID')
    def test_wide_scratch(self):
        x='Q4R_PACK70 enqueue=1 rows=4096 grid=640 first_bits=16 words=1153 check=0'
        self.assertEqual(observed(x)['test70']['dispatch'][0]['grid'],640)
        z=x.replace('check=0','check=1')
        self.assertEqual(observed(z.replace('1153','2304'))['test70']['timing'],'exclude_check')
        for bad in (x.replace('1153','1152'),x.replace('640','639'),x.replace('4096','4097'),z):
            self.assertEqual(observed(bad)['status'],'INVALID')
    def test_time_is_counted_once(self):
        a='Q4R_SPAN63R6 phase=target req=1 round=0 rows=2048 begin_us=12 end_us=90 status=0'
        b='Q4R_PP70 req=1 start=2048 rows=2048 depth=0 full=1 output=1 wait_us=14 after_us=1 media_end=0'
        c='Q4R_BLOCK64 req=1 start=2048 last=4095 rows=2048 guard_begin=92 guard_end=106 end=107 output=1'
        r=observed(a,b,c)
        self.assertEqual(r['test70']['prefill'][0]['elapsed_us'],95)
        self.assertEqual(r['test70']['requests'][0]['prefill'][0]['wait_us'],14)
        self.assertEqual(observed(a,b.replace('wait_us=14','wait_us=15'),c)['status'],'INVALID')
        self.assertEqual(observed(a,b,c.replace('last=4095','last=4096'))['status'],'INVALID')

if __name__=='__main__':unittest.main()
