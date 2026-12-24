"""Only synthetic counters. No device or original field log needed."""
import unittest,json
from gpu73 import audit
from timeline68 import BINS
from unittest.mock import patch
sha='a'*40
flags72='Q4R_TEST72 profile=Fast requested=1 base=0 active=1 gdp=1 moe=1 copy=1 mtp=1 track=1 grid=0 dict=1 fixed=0 load_options=0'
flags73='Q4R_TEST73 profile=Fast requested=1 base=0 active=1 gdp=1 copy=1 mtp=1'
base=f'''Q4R_TEST63 build={sha}
{flags72}
{flags73}
Q4R_GRAPH63R6 graph=37 sample=1 first_rows=3 experts=28 tick_us=125
Q4R_SAMPLE73 graph=37 sample=1 first_rows=3 mode=replay path=gdp73 count=32 raw_us=7.20
Q4R_GPU62 nodes=100 first_rows=3 sample=1 invalid=0 limited=0 marker_us=0.22 {' '.join(k+'_us='+str(12 if k=='dense' else 1) for k in BINS)} w1_us=0.50 w2_us=0.25 span_us=24.00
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
check='Q4R_CHECK73 path=gdp rows=3 equal=1 gdp70=1 reference=1 gdp72=1 disabled=0'
decode='Q4R_MOE72 phase=decode route=w2 rows=2 check=1 routes=20 distinct=18 multi=2 repeated=2 jobs=18 h1=16 h2=2 h3=0 h4=0 groups=1920 busy=1728 weight_reuse=2'
enqueue='Q4R_GDP73 rows=3 enqueue=1 check=0 capture=1 calls=2 grids=1 groups=2112 pair=2'
grid='Q4R_MOE72 phase=prefill route=w2 rows=2048 check=0 enqueue=1 capture=1 calls=8 grid=192 wide=1'
checked_enqueue=enqueue.replace('capture=1','capture=0').replace('check=0','check=1')
checked_log=base.replace('Fast','Check').replace('mode=replay','mode=direct')+checked_enqueue+'\n'+check
def run(s=base):
    with patch('gpu73.build_pin',return_value=sha):return audit(s.splitlines())
class TestGPU(unittest.TestCase):
    def test_graph(self):
        for mode in ('direct','capture','replay'):
            r=run(base.replace('mode=replay','mode='+mode))
            self.assertEqual((r['status'],r['assigned'],r['speed_qualified']),('OBSERVED',1,False))
            k='normal/tg_target/band1/rows3/mtp/'+mode
            self.assertEqual(r['groups_us'][k]['span'],24)
            self.assertEqual(r['path_subsets_us'][k+'/gdp73']['intervals'],32)
            self.assertEqual(r['groups_us'][k]['head'],1)
            self.assertFalse(r['enqueue'])
    def test_exclude(self):
        for a,b in [('tick_us=125','tick_us=89'),('limited=0','limited=1'),('cancelled=0','cancelled=1'),
                    ('Q4R_END55','missing'),('Q4R_END68','missing'),('status=0','status=1'),('mapped=1','mapped=0')]:
            self.assertEqual(run(base.replace(a,b))['assigned'],0,a)
        self.assertEqual(run(base+base.splitlines()[6])['skips']['overlap'],1)
    def test_integrity(self):
        for a,b in [('gdp72=1','gdp72=0'),('rows=3 equal=1','rows=3 equal=0'),
                    ('raw_us=7.20','raw_us=25'),('span_us=24','span_us=NaN'),('graph=37 sample=1 first_rows=3 mode','graph=13 sample=1 first_rows=3 mode'),
                    ('width=2','width=3'),('ctx=32770','ctx=32771'),('disabled=0','disabled=1'),('gdp70=1','gdp70=0'),('path=gdp73','path=other')]:
            self.assertEqual(run(checked_log.replace(a,b))['status'],'INVALID',a)
        for i in [0,1,2,3,4,5,7,8,9,10]:
            self.assertEqual(run(base+base.splitlines()[i])['status'],'INVALID',i)
    def test_path_controls(self):
        old='Q4R_COMPARE71 route=w1 rows=3 values=40960 equal=1 previous=1'
        native='Q4R_CHECK67 route=w1 rows=3 values=40960 equal=1'
        r=run(base+old+'\n'+native)
        self.assertEqual(r['checks'],{'COMPARE71/w1/3':1,'CHECK67/w1/3':1})
        self.assertEqual(r['path_coverage']['gdp73']['assigned_intervals'],32)
        r=run(base.replace('tick_us=125','tick_us=0'))
        self.assertEqual(r['path_coverage']['gdp73']['unassigned_intervals'],32)
        self.assertEqual(run(base+old.replace('previous=1','previous=0'))['status'],'INVALID')
        self.assertEqual(run(base+native.replace('equal=1','equal=0'))['status'],'INVALID')

    def test_block(self):
        pp='\n'.join(l for l in base.splitlines() if not ('ROUND63' in l or 'STEP72' in l)).replace('round=1','round=0')
        line='\nQ4R_BLOCK64 req=959 start=65537 last=65539 rows=3 guard_begin=170 guard_end=190 end=201 output=0'
        self.assertIn('normal/pp_target/band2/rows3/unknown/replay',run(pp+line)['groups_us'])
        self.assertIn('normal/pp_target/bandunknown/rows3/unknown/replay',run(pp+line.replace('170','130'))['groups_us'])
    def test_census(self):
        r=run(base+test_list+decode)
        self.assertEqual(r['status'],'OBSERVED')
        self.assertEqual(r['expert_check']['prefill/w1/2048/long']['live'],20480)
        for a,b in [('h1=16','h1=15'),('last_groups=1024','last_groups=1056'),('passes=7','passes=6'),
                    ('j64=320','j64=319'),('multi=320','multi=321'),('busy=1728','busy=1727'),('full=320','full=321'),
                    ('list=long','list=short'),('repeated=20160','repeated=20161'),('live=20480','live=20479')]:
            self.assertEqual(run(base+(test_list+decode).replace(a,b))['status'],'INVALID',a)
        self.assertEqual(run(base+test_list.splitlines()[0])['status'],'INVALID')
    def test_enqueue(self):
        self.assertEqual(run(enqueue)['status'],'INCOMPLETE')
        self.assertEqual(run(base+enqueue)['enqueue']['gdp73/3']['captures'],1)
        self.assertEqual(run(base+grid)['status'],'INVALID')
        self.assertEqual(run(base.replace('grid=0','grid=1')+grid)['status'],'OBSERVED')
        self.assertEqual(run(base.replace('grid=0','grid=1')+grid.replace('2048','1905'))['status'],'INVALID')
        self.assertEqual(run(base+enqueue.replace('calls=2','calls=3'))['status'],'INVALID')
    def test_controls(self):
        older=base.replace('SAMPLE73','SAMPLE72').replace('gdp73','gdp72')
        off='base=1 active=0 gdp=0 copy=0 mtp=0'
        reference=flags73.split('base=')[0]+off
        for label in (reference,flags73.replace('gdp=1','gdp=0')):
            log=older.replace(flags73,label)
            self.assertEqual(run(log)['status'],'OBSERVED')
            self.assertEqual(run(log)['activation']['expected_gdp'],'gdp72')
            for bad in [base.replace(flags73,label),log+enqueue,log+'Q4R_CHECK73 path=gdp']:
                self.assertEqual(run(bad)['status'],'INVALID')
        prior=flags72.split('base=')[0]+off+' moe=0 track=0 grid=0 dict=1'
        old=base.replace(flags72,prior).replace(flags73,reference.replace('base=1','base=0'))
        self.assertEqual(run(old)['status'],'INVALID')
        legacy=old.replace('SAMPLE73','SAMPLE70').replace('gdp73','gdp')
        self.assertEqual(run(legacy)['status'],'INVALID')
        legacy=legacy.replace(base.splitlines()[7],'')
        self.assertEqual(run(legacy)['status'],'OBSERVED')
        self.assertEqual(run(legacy)['activation']['expected_gdp'],'gdp')
        old_enqueue=enqueue.split(' groups=')[0].replace('GDP73','GDP70')
        self.assertEqual(run(legacy+old_enqueue)['enqueue']['gdp/3']['captures'],1)
        self.assertEqual(run(base+old_enqueue)['status'],'INVALID')
        self.assertEqual(run(legacy+decode)['status'],'INVALID')
        for k in ('mtp','copy'):
            self.assertEqual(run(base.replace(flags73,flags73.replace(k+'=1',k+'=0')))['status'],'OBSERVED')
        self.assertEqual(run(base.replace(flags73,''))['status'],'INCOMPLETE')
        self.assertEqual(run(base.replace(sha,'b'*40))['status'],'INVALID')
    def test_checked_shapes(self):
        for rows in ('2','3','4'):
            log=checked_log.replace('GDP73 rows=3','GDP73 rows='+rows).replace('path=gdp rows=3','path=gdp rows='+rows)
            self.assertEqual(run(log)['checks'],{'gdp73/'+rows:1})
            self.assertEqual(run(log)['status'],'OBSERVED')
        for a,b in [('capture=0','capture=1'),('check=1','check=0'),('mode=direct','mode=replay'),
                    ('reference=1','reference=0'),('GDP73 rows=3','GDP73 rows=4'),('rows=3 equal','rows=5 equal'),
                    (check,''),(checked_enqueue,''),('gdp72=1','gdp72=0')]:
            self.assertEqual(run(checked_log.replace(a,b))['status'],'INVALID',a)
        self.assertEqual(run(base+'Q4R_GDP73 mismatch=1 reference=1 disabled=1 fallback=gdp72')['status'],'INVALID')
        self.assertEqual(run(base+enqueue+'\n'+enqueue)['status'],'INVALID')
        old=checked_log.replace('gdp=1 copy=1','gdp=0 copy=1').replace('gdp72=1','previous_native=1')
        old=old.replace('GDP73','GDP72').replace('CHECK73','CHECK72').replace('SAMPLE73','SAMPLE72').replace('gdp73','gdp72')
        self.assertEqual(run(old)['status'],'OBSERVED')
        self.assertEqual(run(old.replace('previous_native=1','previous_native=0'))['status'],'INVALID')
    def test_time_identity(self):
        other='Q4R_SAMPLE70 graph=37 sample=1 first_rows=3 mode=replay path=w1 count=2 raw_us=17.00'
        for log in (base+other,base+other.replace('17.00','1.00').replace('replay','capture'),
                    base.replace('nodes=100','nodes=31'),base.replace('width=2','width=3')):
            r=run(log)
            self.assertEqual((r['status'],r['assigned'],r['path_subsets_us']),('INVALID',0,{}))
        r=run(base.replace(base.splitlines()[4],enqueue))
        self.assertEqual(r['enqueue']['gdp73/3']['captures'],1)
        self.assertFalse(r['path_subsets_us'])
        self.assertFalse(r['path_coverage'])
    def test_redact(self):
        for line in ('private','Q4R_SAMPLE73 graph=private','Q4R_MOE72 phase=decode route=private rows=4'):
            out=json.dumps(run(base+line))
            self.assertTrue('private' not in out and '959' not in out)
if __name__=='__main__':unittest.main()
