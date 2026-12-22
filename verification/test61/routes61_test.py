import unittest
from routes61 import analyze

class RoutesTest(unittest.TestCase):
    def run_record(self, pair, variant, order):
        return dict(pair=pair, variant=variant, order=order, workload='image', config={'seed': 1}, correct='pass', total_s=10 if variant=='a' else 12, peak_mib=100, routes=[dict(active=1, source=1, width=2, probe='unknown', image=1, rounds=1, offered=2, kept=1, emitted=2, us=100)])
    def test_paired_and_grouped(self):
        runs=[]
        for i in range(3):
            runs += sorted([self.run_record(i, 'a', 1 if i%2==0 else 2), self.run_record(i, 'b', 2 if i%2==0 else 1)], key=lambda r:r['order'])
        result=analyze(runs,'a','b')
        self.assertTrue(result['summary'][0]['minimum_met'])
        self.assertEqual(result['pairs'][0]['delta_s'],2)
        self.assertEqual(result['routes'][0]['rounds'],3)
        self.assertEqual(result['routes'][0]['emitted_per_s'],20000)
    def test_reject_mismatch(self):
        a,b=self.run_record(1,'a',1),self.run_record(1,'b',2)
        b['config']={'seed':2}
        with self.assertRaises(ValueError): analyze([a,b],'a','b')
    def test_unknown_and_non_alternating(self):
        runs=[]
        for i in range(3):
            a,b=self.run_record(i,'a',1),self.run_record(i,'b',2)
            b['correct']='unknown'; runs.extend([a,b])
        result=analyze(runs,'a','b')
        self.assertFalse(result['summary'][0]['minimum_met'])
        self.assertEqual(result['summary'][0]['candidate_correct'],{'unknown':3})

if __name__=='__main__': unittest.main()
