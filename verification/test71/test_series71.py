"""Synthetic nine-image traces with matching full and tail boundaries."""
import json,re,unittest
from series71 import compare,parse
from test_paired import fixture
from test_field71 import CFG
from test_field70 import START,SET,CFG as PRIOR,end
def sample(trial,change=0):
    raw=fixture().replace('messages=2','messages=2 tool_results=1 tokenize_us=3')
    raw=raw.replace('text=2051','text=2051 task_tokens=2060 capacity=4096')
    raw=re.sub(r'(Q4R_BLOCK64 .*?) end=',r'\1 output=1 end=',raw)
    raw=raw.replace('end=50','end='+str(50+change))
    raw=raw.replace('pp_ms=0.080','pp_ms=0.'+str(80+change).zfill(3))
    cfg=CFG if trial else CFG.replace('base=0','base=1').replace('active=1','active=0')
    if not trial:cfg=re.sub(r'( p1=| p2=| decode=| copy=| rank=| pair=| track=)1',r'\g<1>0',cfg)
    return ['ignored private value','Q4R_TEST63 build='+'f'*40]+START+[SET,PRIOR,cfg]+raw.splitlines()+end(prompt=2058,gen=2,pp_us=80+change,tg_us=50,cached=2,media=1)
class Tests(unittest.TestCase):
    def test_compare(self):
        rows=[parse(sample(t,delta)) for t,delta in [(0,0),(1,-1),(1,-3),(0,0),(0,1),(1,-1)]]
        report=compare(rows)
        self.assertNotIn('private',json.dumps(report))
        self.assertTrue(report['minimum_pairs'])
        self.assertFalse(report['more_pairs_needed'])
        self.assertEqual(report['metrics']['pp_us']['pairs_us'],[-1,-3,-2])
        self.assertEqual(report['depth32k'][0]['delta_us']['median'],-2)
        self.assertTrue(compare(rows[:2])['more_pairs_needed'])
        self.assertTrue(compare([dict(r,metrics=rows[0]['metrics']) for r in rows])['more_pairs_needed'])
    def test_failure(self):
        a,b=[parse(sample(t)) for t in (0,1)]
        for x in [[],[a],[a,a],[a,b,a,b],[a,dict(b,build='0'*40)],[a,dict(b,geometry=[])]]:
            with self.assertRaises(ValueError):compare(x)
        for key,new in [('pos_end=2051','pos_end=2052'),('ok=1','ok=0'),('Fast','Check'),('requested=1','requested=0')]:
            with self.assertRaises(ValueError):parse([x.replace(key,new) for x in sample(0)])
if __name__=='__main__':unittest.main()
