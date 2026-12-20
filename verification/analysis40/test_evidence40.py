import json
import unittest
from evidence40 import analyze

REQUEST = 'Q4R_REQUEST cached=0 pp=100 pp_ms=400 gen=3 gen_ms=40 drafted=0 accepted=0 verifies=0 restores=0'
TLAR = ['Q4R_TLAR40 model=muse searches=7 collisions=1 search_us=15 ingest_us=23'] + [
    f'Q4R_TLAR40 variant={v} offered=4 first=2 false_first=1 prefix=3 complete=2 incomplete=2 target=1 draft=0 text=1 replay=0' for v in range(4)]
PREFIX = 'Q4R_PREFIX40 enabled=1 text=1 resident=100 input=120 common=98 reused=90 scan_us=8'


class Evidence(unittest.TestCase):
    def test_summary(self):
        r = analyze([PREFIX, REQUEST, *TLAR])
        self.assertFalse(r['exclude_timing40'])
        self.assertEqual(len(r['observations40']['shadows'][0]['variants']), 4)
        self.assertEqual(r['observations39']['cold']['new_tps'], 250)
        self.assertEqual(r['observations40']['prefixes'][0]['reused'], 90)
    def test_truncation(self):
        for rows in (TLAR[:-1], TLAR[1:], TLAR[:2] + TLAR[1:]):
            self.assertTrue(analyze([REQUEST, *rows])['exclude_timing40'])
    def test_balance(self):
        for k, v in [('prefix=3','prefix=7'), ('complete=2','complete=3'), ('target=1','target=0'),
                     ('offered=4','offered=8'), ('false_first=1','false_first=3')]:
            self.assertTrue(analyze([REQUEST] + [line.replace(k,v) for line in TLAR])['malformed'])
    def test_launch(self):
        rows = ['Q4R_MUSE40_DOWN_LAUNCH rows=2048 launches=128',
                'Q4R_MUSE40_PAIR_LAUNCH rows=2048 tile=96 launches=4',
                'Q4R_MUSE40_G5_LAUNCH direction=down rows=512 tile=64 launches=2',
                'Q4R_MUSE40_PLAN direction=up rows=512 prior=32 requested=64 chosen=32 accepted=0 eligible_count=1 applied_count=0']
        r = analyze([REQUEST, *rows])
        self.assertFalse(r['exclude_timing40'])
        self.assertEqual(len(r['observations40']['launch_samples']), 3)
        self.assertTrue(analyze([rows[-1].replace('chosen=32','chosen=64'), REQUEST])['malformed'])
    def test_diagnostics(self):
        for row in ['Q4R_N5_ROUTE_REUSE launch=1 tokens=1024 experts=512 picks=10 packed=1',
                    'Q4R_GDP40 executed=1 tokens=1536 heads=32',
                    'Q4R_N5_DISPATCH layout=compact J=48 tokens=1024 K=768 M=4096',
                    'Q4R_N5B_GROUPED launch=1 J=16 tokens=512 K=4096 M=768']:
            r = analyze([row, REQUEST])
            self.assertFalse(r['malformed'])
            self.assertTrue(r['exclude_timing40'])
        r = analyze(['Q4R_GDP40 dispatch=1 tokens=1536 heads=32', REQUEST])
        self.assertFalse(r['observations40']['launch_samples'][0]['device'])
    def test_privacy(self):
        for row in ['Q4R_CONTEXT40 model=private prefix=1', PREFIX + ' scan_us=9',
                    'Q4R_MUSE40_PAIR_LAUNCH rows=private tile=64 launches=1', PREFIX.replace('common=98','common=111')]:
            r = analyze(['private',row, REQUEST])
            self.assertTrue(r['exclude_timing40'])
            self.assertNotIn('private', json.dumps(r))

if __name__ == '__main__':
    unittest.main()
