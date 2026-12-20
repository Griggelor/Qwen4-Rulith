import json
import unittest
from evidence42 import analyze
from test_evidence42 import WIDE, short_log
from windows42 import combine

D = 'Q4R_DRAFT42 schema=1 active=1'
V = 'Q4R_MUSE42_VERIFY_LAUNCH rows=3 mode=1 launches=1'
C = 'Q4R_MUSE42_CHECK pass=1 rows=3 mode=1 pairs=1'
P = 'Q4R_MUSE42_PREFILL_LAUNCH rows=1024 tile=128 lds=56832 launches=1'
Q = 'Q4R_MUSE42_PREFILL_CHECK pass=1 rows=1024 pairs=1'
T = 'Q4R_MUSE42_TAIL_LAUNCH rows=614 launches=1'


class HipTests(unittest.TestCase):
    def test_numeric(self):
        for mode in ('1', '2', '3'):
            sample = [D, P, V.replace('mode=1', 'mode='+mode), T,
                      T.replace('614','1999').replace('launches=1','launches=2')]
            result = analyze(['private input'] + sample + WIDE)
            self.assertFalse(result['exclude_timing42'])
            self.assertNotIn('private', json.dumps(result))
            obs = result['observations42']
            self.assertEqual(obs['draft_active'], 1)
            self.assertEqual(len(obs['last_launch_reports']), 3)

    def test_checks(self):
        for seq in ([P,Q,V,C], ['Q4R_MUSE42_CHECK skipped=capture fallback=1']):
            r = analyze(seq + WIDE)
            self.assertTrue(r['exclude_timing42'] and r['observations42']['diagnostic'])
            self.assertFalse(r['malformed'])
            with self.assertRaises(ValueError):
                combine([seq + WIDE])

    def test_malformed(self):
        for seq in ([D,D], [V,V], [P.replace('56832','0')], [V.replace('mode=1','mode=4')],
                    [T.replace('614','512')], [Q], [V,C,C], [V,C.replace('pairs=1','pairs=2')],
                    [P,Q.replace('pass=1','pass=0')], ['Q4R_MUSE42_CHECK pass=0 rows=3 projection=1']):
            r = analyze(seq+WIDE)
            self.assertTrue(r['malformed'] and r['exclude_timing42'])

    def test_widths(self):
        s = combine([WIDE, short_log()])
        self.assertEqual(s['sources']['lookup'][5]['acceptance_pct'], 80)
        self.assertEqual(s['sources']['lookup'][5]['shorter'], 2)
        self.assertAlmostEqual(s['sources']['lookup'][5]['break_even_pct'], 20)
        self.assertAlmostEqual(s['sources']['lookup'][5]['plus_3pct'], 21.2)
        self.assertEqual(s['total']['timed'], 7)
