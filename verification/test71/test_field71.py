"""Synthetic input only. Reject invalid new data and retain legacy gates."""
import json,unittest
from field71 import summarize
from test_field70 import PREFIX,G,RAW,S,SPAN,end,J,Q
CFG='Q4R_TEST71 profile=Fast requested=1 base=0 active=1 p1=1 p2=1 decode=1 copy=1 rank=1 pair=1 track=1'
P='Q4R_P171 rows=2048 enqueue=1 tile=256 mmb=3 check=0 capture=1 calls=4'
X='Q4R_P271 enqueue=1 rows=2048 base_grid=320 up_grid=48 down_grid=96 check=0'
D='Q4R_DECODE71 route=w1 rows=3 enqueue=1 check=1 capture=0 groups=512 pair=2 calls=1'
C='Q4R_COMPARE71 route=w1 rows=3 values=122880 equal=1 previous=1'
B='Q4R_CHECK67 route=w1 rows=3 values=122880 equal=1'
A='Q4R_BITS71 rows=2048 equal=1 reference=1'
R='Q4R_RANK71 impl=sse2 block=16 count=262144'
T='Q4R_TRACK71 req=1 route=mtp width=3 rounds=4 mapped=4 pre_us=30 target_us=60 post_us=10 n0=1 n1=1 n2=1 n3=1 n4=0 n5=0'
H='Q4R_ROUND68 req=1 route=mtp width=3 rounds=4 kept=6 zero=1 full=1 us=100'
Y='Q4R_COPY71 req=1 enabled=1 learned=3 matched=12 rerouted=11 trimmed=1 skipped=0 expired=0 cleared=2'
L='Q4R_PAIR71 req=1 rounds=48 eligible=23 added=23 fitted=1 budget=0 stop=0 single=0'
GPU=S.replace('SAMPLE70','SAMPLE71').replace('path=mmb','path=direct_qkv')
def run(*lines):
    return summarize(iter(PREFIX+[CFG,*lines]+end()))
def check(*lines):
    return summarize(x.replace('Fast','Check').replace('graphs_off=0','graphs_off=1') for x in PREFIX+[CFG,*lines]+end())
class Cases(unittest.TestCase):
    def test_legacy(self):
        self.assertEqual(summarize(PREFIX+end())['status'],'INCOMPLETE')
        self.assertEqual(run(CFG)['status'],'INVALID')
        self.assertEqual(run(P,X,R)['status'],'OBSERVED')
        self.assertNotIn('mmb_not_seen',run(P)['notices'])
        self.assertEqual(run(X.replace('up_grid=48','up_grid=47'))['status'],'INVALID')
        self.assertEqual(run(P.replace('2048','1905'))['status'],'INVALID')
        self.assertEqual(run(P.replace('2048','1905').replace('256','128'))['status'],'OBSERVED')
        self.assertEqual(run(R.replace('sse2','avx2'))['status'],'INVALID')
        self.assertEqual(run(D.replace('512','96'))['status'],'INVALID')
    def test_checks(self):
        self.assertEqual(run(A.replace('equal=1','equal=0'))['status'],'INVALID')
        self.assertEqual(run(C.replace('equal=1','equal=0'))['status'],'INVALID')
        self.assertEqual(run(C.replace('122880','122881'))['status'],'INVALID')
        self.assertIn('missing_reference71',check(D,C)['notices'])
        self.assertIn('missing_reference71',check(D,B)['notices'])
        r=check(D,C,B)['test71']
        self.assertTrue(r['dispatch'][0]['equal_markers'])
        self.assertEqual(r['timing'],'exclude_check')
    def test_metrics(self):
        r=run(H,T,Y+' private=sample-text',J,L)
        self.assertEqual(r['status'],'OBSERVED')
        self.assertNotIn('sample-text',json.dumps(r))
        p=r['test71']['requests'][0]['phases'][0]
        self.assertEqual((p['survival'],p['us_per_step']),([3,2,1],10))
        v=r['test71']['requests'][0]['verification']
        self.assertEqual((v['verified_steps'],v['target_share']),(10,.6))
        self.assertIsNone(run(H,T.replace('mapped=4','mapped=2'))['test71']['requests'][0]['verification']['target_share'])
        self.assertFalse(summarize(PREFIX+[CFG,H,T,end()[0]])['test71']['requests'])
        self.assertIn('partial_phase',run(H,T.replace('mapped=4','mapped=3').replace('60','30'))['notices'])
        self.assertIn('orphan_phase',run(T)['notices'])
        for bad in [Y.replace('learned=3','learned=1'),Y.replace('11','12'),T.replace('n3=1','n3=0'),
                    T.replace('60','61'),T.replace('n3=1 n4=0','n3=0 n4=1'),L.replace('48','47')]:
            self.assertEqual(run(H,J,bad)['status'],'INVALID')
        r=summarize(PREFIX+[CFG,H,T,Y]+end(cancelled=1))
        self.assertFalse(r['test71']['requests'])
    def test_proposal(self):
        cost='Q4R_DIST71 owner=strix path=compact rows=10 fetch_us=14 select_us=30 sample_us=20 late_us=0'
        r=run(cost,Q)
        self.assertEqual(len(r['test71']['proposal_snapshots']),1)
        self.assertEqual(run(Q,cost,cost.replace('30','29'))['status'],'INVALID')
        self.assertEqual(run(Q,cost.replace('late_us=0','late_us=1'))['status'],'INVALID')
        self.assertIn('partial_proposal_times',run(Q,cost.replace('10','9'))['notices'])
        self.assertIn('orphan_proposal_times',run(cost)['notices'])
        self.assertEqual(run(L.replace('single=0','single=1'),J)['status'],'INVALID')
    def test_timing(self):
        self.assertFalse(run(P,G,GPU)['test71']['sampled'])
        self.assertFalse(run(P,G,GPU,RAW,SPAN,SPAN)['test71']['sampled'])
        self.assertEqual(run(P,G,GPU,GPU)['status'],'INVALID')
        self.assertFalse(run(P,G,GPU,RAW.replace('limited=0','limited=1'),SPAN)['test71']['sampled'])
        entry=run(P,G,GPU,RAW,SPAN)['test71']['sampled'][0]
        self.assertEqual((entry['phase'],entry['raw_us'],entry['intervals']),('pp_target',10.25,4))
if __name__=='__main__':unittest.main()
