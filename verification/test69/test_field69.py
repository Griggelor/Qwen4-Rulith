import unittest,json
from field69 import summarize
from test_field68 import START,COPY,end
SET='Q4R_TEST69 profile=Fast requested=1 base=0 pack=1 stripe=1 d2=1 embedding=1 shadow=1 inherited=0'
J='Q4R_JIT69 req=1 shadow=1 candidates=61 rounds=48 added=37 rejected=12 gaps=0 tested=29 covered=20 hits=14 existing=18 both=10 extra=4 us=30022 stop=0'
P='Q4R_PACK69 enqueue=1 rows=2048 grid=320 words=833 check=0'
E='Q4R_STRIPE69 enqueue=1 rows=3 stripes=2 check=0'
D='Q4R_D269 path=compact count=10 check=0 equal=0 deferred=1 reason=ok'
class Cases(unittest.TestCase):
    def test_evidence(self):
        r=summarize(iter(START+[SET,P,E,D]+COPY+[J]+end()))
        self.assertEqual(r['status'],'OBSERVED')
        a=r['test69']['observer']
        self.assertEqual((a['neither'],a['existing_only'],a['totals']['extra']),(7,8,4))
        self.assertEqual(r['notices']['unpaired_enqueue'],2)
        self.assertEqual(r['dictionary']['combined_kept'],18)
    def test_grouping(self):
        r=summarize(START+[SET,J]+COPY+end())
        item=r['test69']['shadow_rows'][0]
        self.assertEqual((item['group'],item['candidate_band'],item['copy_outcome']),('text_fresh','multiple','accepted'))
        self.assertEqual(r['per_request'][0]['observer']['hits'],14)
        self.assertEqual(r['test69']['observer']['groups'][0]['existing'],18)
        r=summarize(START+[SET,J]+end()+end(2))
        self.assertEqual(r['test69']['shadow_rows'][0]['group'],'ambiguous')
        self.assertTrue(all('observer' not in row for row in r['per_request']))
    def test_missing(self):
        self.assertEqual(summarize(START+end())['status'],'INCOMPLETE')
        r=summarize(START+[SET]+end())
        self.assertTrue(all(k+'_unobserved' in r['notices'] for k in ('pack','stripe','d2','shadow')))
    def test_checks(self):
        for bad in [E.replace('stripes=2','stripes=1'),P.replace('833','831'),J.replace('extra=4','extra=5'),J.replace('stop=0','stop=8'),D.replace('10','11'),D.replace('check=0','check=1').replace('deferred=1','deferred=0'),SET]:
            r=summarize(START+[SET,bad]+end())
            self.assertEqual(r['status'],'INVALID',bad)
            self.assertFalse(r.get('timings'))
    def test_privacy(self):
        for line in [J+' secret=PRIVATE',SET.replace('Fast','PRIVATE'),D.replace('ok','PRIVATE'),'Q4R_D269 count=PRIVATE']:
            self.assertNotIn('PRIVATE',json.dumps(summarize(START+[line]+end())))
    def test_observer_exclusion(self):
        r=summarize(START+[SET,J]+end(cancelled=1)+end(2))
        self.assertEqual(r['test69']['observer']['included_requests'],0)
        self.assertTrue(r['test69']['observer']['coverage'] is None)
    def test_shapes(self):
        r=summarize(START+[SET]+end(1,2048,128,cached=131070)+end(2,2048,128)+end(3,131072,512)+end(4,2048,128,cached=70)+end(5,2048,128,media=1))
        self.assertEqual([x['reference_depth'] for x in r['test69']['prefix_cases']],[131072,0])
        self.assertIn('text_131072',r['timings'])
    def test_fallback(self):
        r=summarize(START+[SET,'Q4R_D269 path=fallback count=512 check=0 equal=0 deferred=0 reason=metadata']+end())
        self.assertEqual(r['status'],'OBSERVED')
        self.assertTrue(r['notices']['d2_unobserved'])
if __name__=='__main__':unittest.main()
