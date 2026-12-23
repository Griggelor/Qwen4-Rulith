from pathlib import Path
import importlib.util
import sys
import unittest

p=Path(__file__).with_name('planner63.py')
spec=importlib.util.spec_from_file_location('planner63',p)
m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m)


def baseline(start, length, mutable=True):
    n,r=divmod(length,2048)
    return m.Segment(start,start+length,(2048,)*n+((r,) if r else ()),mutable)


class Plan63(unittest.TestCase):
    def assert_invariants(self, old, new):
        self.assertEqual(len(old),len(new))
        for a,b in zip(old,new):
            self.assertEqual((a.start,a.end,a.mutable),(b.start,b.end,b.mutable))
            self.assertEqual(sum(b.pieces),b.end-b.start)
            self.assertTrue(all(1<=n<=2048 for n in b.pieces))
            self.assertEqual(a.pieces[:-2],b.pieces[:-2])
            self.assertEqual(len(a.pieces),len(b.pieces))

    def test_requested_widths(self):
        # Synthetic demonstration measurements, not device benchmark results.
        cost={i:float(i+100+(300 if i==1 else 0)) for i in range(1,2049)}
        for n in (2047,2048,2049,4097,4600,5632,12288,12289):
            old=[baseline(0,n)]; out=m.plan(old,cost); self.assert_invariants(old,out)
        p=m.plan([baseline(0,4097)],cost)[0].pieces
        self.assertEqual(p[0],2048); self.assertEqual(sum(p[-2:]),2049)
        self.assertNotEqual(p[-1],1)

    def test_cost_and_ties(self):
        old=[baseline(0,4097)]
        self.assertEqual(m.plan(old,{2048:5,1:10,1024:3,1025:3})[0].pieces,(2048,1024,1025))
        self.assertEqual(m.plan(old,{2048:5,1:1,1024:3,1025:3}),old)
        self.assertEqual(m.plan(old,{1024:3,1025:3}),old)
        self.assertEqual(m.plan(old,{}),old)

    def test_checkpoint_refused_and_late_truncation(self):
        for n in (2049,4097):
            old=[baseline(0,n,False)]
            self.assertEqual(m.plan(old,{2048:5,1:10,1024:3,1025:3}),old)
        # Truncation is represented by the actual shortened interval and locked.
        old=[baseline(0,3001,False)]; self.assertEqual(m.plan(old,{}),old)

    def test_media_and_boundaries(self):
        old=[baseline(0,4097),baseline(4102,2049)]  # media gap [4097,4102)
        new=m.plan(old,{2048:5,1:10,1024:3,1025:3})
        self.assert_invariants(old,new)
        self.assertEqual(new[0].end,4097); self.assertEqual(new[1].start,4102)

    def test_invalid_inputs(self):
        for segs in ([m.Segment(0,5,(6,))],[m.Segment(0,2049,(2049,))],
                     [baseline(0,5),baseline(4,5)],[m.Segment(0,1,(True,))]):
            with self.assertRaises(ValueError): m.plan(segs,{})
        for cost in ({1:float('nan')},{1:-1},{2049:1},{1:float('inf')}):
            with self.assertRaises(ValueError): m.plan([baseline(0,1)],cost)

if __name__ == '__main__': unittest.main()
