"""Only synthetic counters. No device or original field log needed."""
import unittest,json
from gpu72 import audit,here
from timeline68 import BINS
sha=json.loads((here/'server.json').read_bytes())['commit']
base=f'''Q4R_TEST63 build={sha}
Q4R_TEST72 profile=Fast active=1 grid=0 moe=1
Q4R_GRAPH63R6 graph=37 sample=1 first_rows=3 experts=28 tick_us=125
Q4R_SAMPLE72 graph=37 sample=1 first_rows=3 mode=replay path=gdp72 count=32 raw_us=7.20
Q4R_GPU62 first_rows=3 sample=1 invalid=0 limited=0 marker_us=0.22 {' '.join(k+'_us='+str(12 if k=='dense' else 1) for k in BINS)} w1_us=0.50 w2_us=0.25 span_us=24.00
Q4R_SPAN63R6 phase=target req=959 round=1 rows=3 begin_us=100 end_us=160 status=0
Q4R_STEP72 req=959 round=1 route=0 width=2 keep=1 match=0 depth=32769 mapped=1 us=88 target_us=60
Q4R_ROUND63 req=959 round=1 offered=2 accepted=1 following=2 source=1 rows=3 ctx=32770 replay=0
Q4R_END68 req=959 prompt=2 gen=3 draft=2 accepted=1 pp_us=4 tg_us=90 restores=0 replay=0 cancelled=0 truncated=0 media=0 cached=0
id 0 | task 959 | Q4R_END55 gen=3 stop=1 stream_through=3 cancelled=0
'''
test_list='''Q4R_MOE72 phase=prefill route=w1 rows=2048 check=1 list=long tiles=320 full=320 live=20480 slots=20480 j16=0 j32=0 j48=0 j64=320 groups=1536 busy=1536 passes=7 last_groups=1024 list_us=11.50
Q4R_MOE72 phase=prefill route=w1 rows=2048 check=1 list=short tiles=0 full=0 live=0 slots=0 j16=0 j32=0 j48=0 j64=0 groups=1536 busy=0 passes=0 last_groups=0 list_us=0.09
Q4R_MOE72 phase=prefill route=w1 rows=2048 check=1 routes=20480 distinct=320 multi=320 repeated=20160
'''
check='Q4R_CHECK72 path=gdp rows=3 equal=1 gdp70=1 reference=1 previous_native=1 disabled=0'
decode='Q4R_MOE72 phase=decode route=w2 rows=2 check=1 routes=20 distinct=18 multi=2 repeated=2 jobs=18 h1=16 h2=2 h3=0 h4=0 groups=1920 busy=1728 weight_reuse=2'
enqueue='Q4R_GDP72 rows=3 enqueue=1 check=0 capture=1 calls=2 grids=1 groups=2112 pair=2'
grid='Q4R_MOE72 phase=prefill route=w2 rows=2048 check=0 enqueue=1 capture=1 calls=8 grid=192 wide=1'
def run(s=base):return audit(s.splitlines())
class TestGPU(unittest.TestCase):
    def test_graph(self):
        for mode in ('direct','capture','replay'):
            r=run(base.replace('mode=replay','mode='+mode))
            self.assertEqual((r['status'],r['assigned'],r['speed_qualified']),('OBSERVED',1,False))
            k='normal/tg_target/band1/rows3/mtp/'+mode
            self.assertEqual(r['groups_us'][k]['span'],24)
            self.assertEqual(r['path_subsets_us'][k+'/gdp72']['intervals'],32)
            self.assertEqual(r['groups_us'][k]['head'],1)
            self.assertFalse(r['enqueue'])
    def test_exclude(self):
        for a,b in [('tick_us=125','tick_us=89'),('limited=0','limited=1'),('cancelled=0','cancelled=1'),
                    ('Q4R_END55','missing'),('Q4R_END68','missing'),('status=0','status=1'),('mapped=1','mapped=0')]:
            self.assertEqual(run(base.replace(a,b))['assigned'],0,a)
        self.assertEqual(run(base+base.splitlines()[5])['skips']['overlap'],1)
    def test_integrity(self):
        for a,b in [('previous_native=1','previous_native=0'),('rows=3 equal=1','rows=3 equal=0'),
                    ('raw_us=7.20','raw_us=25'),('span_us=24','span_us=NaN'),('graph=37 sample=1 first_rows=3 mode','graph=13 sample=1 first_rows=3 mode'),
                    ('width=2','width=3'),('ctx=32770','ctx=32771'),('disabled=0','disabled=1'),('gdp70=1','gdp70=0'),('path=gdp72','path=other')]:
            self.assertEqual(run((base+check).replace(a,b))['status'],'INVALID',a)
        for i in [0,1,2,3,4,6,7,8,9]:
            self.assertEqual(run(base+base.splitlines()[i])['status'],'INVALID',i)
    def test_path_controls(self):
        old='Q4R_COMPARE71 route=w1 rows=3 values=40960 equal=1 previous=1'
        native='Q4R_CHECK67 route=w1 rows=3 values=40960 equal=1'
        r=run(base+old+'\n'+native)
        self.assertEqual(r['checks'],{'COMPARE71/w1/3':1,'CHECK67/w1/3':1})
        self.assertEqual(r['path_coverage']['gdp72']['assigned_intervals'],32)
        r=run(base.replace('tick_us=125','tick_us=0'))
        self.assertEqual(r['path_coverage']['gdp72']['unassigned_intervals'],32)
        self.assertEqual(run(base+old.replace('previous=1','previous=0'))['status'],'INVALID')
        self.assertEqual(run(base+native.replace('equal=1','equal=0'))['status'],'INVALID')

    def test_block(self):
        pp='\n'.join(l for l in base.splitlines() if not ('ROUND63' in l or 'STEP72' in l)).replace('round=1','round=0')
        line='\nQ4R_BLOCK64 req=959 start=65537 last=65539 rows=3 guard_begin=170 guard_end=190 end=201 output=0'
        self.assertIn('normal/pp_target/band2/rows3/unknown/replay',run(pp+line)['groups_us'])
        self.assertIn('normal/pp_target/bandunknown/rows3/unknown/replay',run(pp+line.replace('170','130'))['groups_us'])
    def test_census(self):
        r=run(base+test_list+decode+'\n'+check)
        self.assertEqual(r['status'],'OBSERVED')
        self.assertEqual(r['expert_check']['prefill/w1/2048/long']['live'],20480)
        for a,b in [('h1=16','h1=15'),('last_groups=1024','last_groups=1056'),('passes=7','passes=6'),
                    ('j64=320','j64=319'),('multi=320','multi=321'),('busy=1728','busy=1727'),('full=320','full=321'),
                    ('list=long','list=short'),('repeated=20160','repeated=20161'),('live=20480','live=20479')]:
            self.assertEqual(run(base+(test_list+decode).replace(a,b))['status'],'INVALID',a)
        self.assertEqual(run(base+test_list.splitlines()[0])['status'],'INVALID')
    def test_enqueue(self):
        self.assertEqual(run(enqueue)['status'],'INCOMPLETE')
        self.assertEqual(run(base+enqueue)['enqueue']['gdp72/3']['captures'],1)
        self.assertEqual(run(base+grid)['status'],'INVALID')
        self.assertEqual(run(base.replace('grid=0','grid=1')+grid)['status'],'OBSERVED')
        self.assertEqual(run(base.replace('grid=0','grid=1')+grid.replace('2048','1905'))['status'],'INVALID')
        self.assertEqual(run(base+enqueue.replace('calls=2','calls=3'))['status'],'INVALID')
    def test_redact(self):
        for line in ('private','Q4R_SAMPLE72 graph=private','Q4R_MOE72 phase=decode route=private rows=4'):
            out=json.dumps(run(base+line))
            self.assertTrue('private' not in out and '959' not in out)
if __name__=='__main__':unittest.main()
