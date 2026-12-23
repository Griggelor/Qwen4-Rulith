import importlib.util
from pathlib import Path
import unittest

p=Path(__file__).resolve().parents[3]/'research/test63/experts/expert63.py'
spec=importlib.util.spec_from_file_location('expert63',p)
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

class TestE0(unittest.TestCase):
    def test_equal_routes(self):
        r=m.summarize([list(range(10))]*4)
        self.assertEqual((r['routes'],r['unique_experts']),(40,10))
        self.assertEqual(r['multiplicity_histogram'][4],10)
    def test_different_routes(self):
        r=m.summarize([list(range(i*10,(i+1)*10)) for i in range(4)])
        self.assertEqual((r['routes'],r['unique_experts']),(40,40))
        self.assertEqual(r['multiplicity_histogram'][1],40)
    def test_duplicates_and_bounds(self):
        r=m.summarize([[511]*10]); self.assertEqual(r['multiplicity_histogram'][10],1)
        for rows in ([], [[0]*9], [[512]*10], [[-1]*10], [[True]*10], [[0]*10]*5):
            with self.assertRaises(ValueError): m.summarize(rows)
    def test_totals(self):
        for t in range(1,5):
            r=m.summarize([[((i*3+j)%17) for j in range(10)] for i in range(t)])
            hist=r['multiplicity_histogram']
            self.assertEqual(sum(hist),r['unique_experts'])
            self.assertEqual(sum(i*c for i,c in enumerate(hist)),10*t)

if __name__ == '__main__': unittest.main()
