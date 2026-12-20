import unittest

from test_evidence41 import ON_LOG, OFF_LOG
from windows41 import summary, windows, widths

CHUNK='Q4R_SERVER_WINDOW schema=1 passes=1 rows=2048 wall_us=3000000 draft_us=0 decode_us=100100 catchup_us=2899800 sample_us=0 gap_us=100'
DEC='Q4R_SERVER_WINDOW schema=1 passes=35 rows=100 wall_us=3300000 draft_us=400000 decode_us=2700000 catchup_us=100000 sample_us=99990 gap_us=10'

class WindowTests(unittest.TestCase):
    def test_scoped_windows(self):
        w,r=windows([CHUNK,DEC]+ON_LOG+[CHUNK]+OFF_LOG)
        self.assertEqual(1,w['chunks']['passes'])
        self.assertEqual(35,w['generate']['passes'])
        self.assertEqual(0,w['other_windows'])
        self.assertEqual(4,summary(r)['timed'])
        self.assertEqual(50,summary(r)['decode_tps'])
        self.assertEqual(2,summary(r)['yield_per_round'])
        r[0]['restores']=1
        with self.assertRaises(ValueError):
            summary(r)
        with self.assertRaises(ValueError):
            widths(r)
    def test_threshold(self):
        row=dict(source='mtp',rounds=10,offered=30,kept=16,through_us=1000000,
                 width=3,reached=[10,8,5],hit=[8,5,3])
        w=widths([dict(rounds=[row],accounting='balanced',restores=0)])['mtp'][3]
        self.assertEqual(w['full_prefix_pct'],30.)
        self.assertAlmostEqual(w['extra_ms_at_break_even']['70'],100*0.7*3/26,4)
    def test_exclude(self):
        for bad in (CHUNK+' rows=2048',CHUNK.replace('schema=1','schema=0'),DEC.replace('passes=35','passes=-35')):
            with self.assertRaises(ValueError):
                windows([bad]+ON_LOG)
        w,_=windows([DEC.replace('gap_us=10','gap_us=200000')]+ON_LOG)
        self.assertIsNone(w['generate'])
        self.assertEqual(w['other_windows'],1)

if __name__=='__main__':
    unittest.main()
