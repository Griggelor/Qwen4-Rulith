import json,unittest
from field74 import audit,run,compare
from test_series73 import fixture
from test_gpu73 import base as graph_sample

def sample(q=1,m=0,us=90):
    s=fixture(us=us)
    prefix=['Q4R_OPTION63 key=Q4R_GPU62 inherited=0 matched=1',
            'Q4R_COMPLETE63 permitted=1 timeline_override=0 diagnostic=1',
            f'Q4R_TEST74 profile=Fast requested=1 base={int(q==m==0)} active=1 query={q} metrics={m} inherited_query=0 inherited_metrics=0']
    end=[f'Q4R_REPLAY74 phase=2 rows=2 query={q} metrics={m} direct=1 capture=1 replay=1 ready=0 busy={q} r1=0 r2=1 r3=0 r4=0 d2h=0 sync=0 superseded=0 tick_us=120',
         'Q4R_SPAN63R6 phase=target req=1 round=1 rows=2 begin_us=110 end_us=150 status=0']
    trace=[z.replace('first_rows=3','first_rows=2') for z in graph_sample.splitlines()
           if z.startswith(('Q4R_GRAPH63','Q4R_SAMPLE','Q4R_GPU62'))]
    return prefix+s+end+(trace if m==2 else [])
class Field(unittest.TestCase):
    def test_normal(self):
        for q,m,p in [(1,0,'Fast'),(0,0,'Base'),(0,1,'Markers'),(0,2,'Timing')]:
            e=audit(sample(q,m))
            self.assertEqual((e['status'],e['profile']),('OBSERVED',p))
            self.assertFalse(e['quality_and_speed_proven'])
    def test_wrong(self):
        for old,new in [('busy=1','busy=0'),('r2=1','r2=0'),('r2=1','r2=1 r1=0'),('sync=0 superseded','sync=1 superseded'),
                        ('query=1','query=0'),('metrics=0 inherited_query','metrics=2 inherited_query'),
                        ('timeline_override=0','timeline_override=1'),('matched=1','matched=0')]:
            self.assertEqual(audit([s.replace(old,new) for s in sample()])['status'],'INVALID')
        self.assertEqual(audit(sample()+['Q4R_GPU62 sample=7'])['status'],'INVALID')
        self.assertEqual(audit(sample()+sample())['status'],'INVALID')
    def test_no_assignment(self):
        for change in ['phase=draft','phase=verify','phase=carry','round=2','rows=3','begin_us=130','status=1']:
            k=change.split('=')[0]
            a=sample()
            a[-1]=' '.join(change if t.startswith(k+'=') else t for t in a[-1].split())
            self.assertEqual(audit(a)['status'],'INCOMPLETE')
        a=sample()
        for case in [[s.replace('pair=0','pair=1') if 'Q4R_BLOCK68 ' in s else s for s in a],a[:-2],a[:-1],a+[a[-1]],sample(0,2)[:-1]]:
            self.assertEqual(audit(case)['status'],'INCOMPLETE')
    def test_series(self):
        seq=[run(sample(q,0,90+i)) for i,q in enumerate([0,1,1,0,0,1])]
        self.assertEqual(compare(seq)['pairs'],3)
        for bad in [seq[:4],seq[:4]+seq[:2],seq[:2]+seq[2:4][::-1]+seq[4:],seq[:-1]+[run(sample(0,2,130))]]:
            with self.assertRaises((ValueError,KeyError)):compare(bad)
    def test_confounds(self):
        for issue in ['Q4R_VETO74 external_graph_controls=1','Q4R_REPLAY74 phase=2','Q4R_TEST74 profile=Fast']:
            self.assertEqual(audit(sample()+[issue])['status'],'INVALID')
        self.assertNotEqual(audit(sample(0,2)[:-1]+['Q4R_GPU62 sample=1'])['status'],'OBSERVED')
        self.assertTrue(audit(sample(0,2))['marker_execution_verified'])
    def test_redact(self):
        self.assertNotIn('privateXYZ',json.dumps(audit(sample()+['privateXYZ'])))
