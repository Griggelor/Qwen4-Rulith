"""One consensus draw and one mixed chain. All observations are synthetic."""
import unittest
from session import audit, group, ROOT, json
from test_field71 import CFG
from test_field70 import START, SET, CFG as PRIOR
from test_field68 import BLOCKS, PLAN

PIN = json.loads((ROOT / 'test71/server.json').read_bytes())['commit']
TRACE = START + [SET, PRIOR, CFG, 'Q4R_TEST63 build=' + PIN,
    'Q4R_INPUT64 req=1 files=0 tool_results=0 tokenize_us=7',
    'Q4R_ADMIT66 req=1 dict=1 shadow=0 sampled=1 seeded=0 media=0',
    'Q4R_ROUND63 req=1 round=1 source=2 offered=1 accepted=1 following=2 rows=2 replay=0',
    'Q4R_ROUND63 req=1 round=2 source=1 offered=3 accepted=2 following=3 rows=4 replay=0',
    'Q4R_ROUND68 req=1 route=consensus width=1 rounds=1 kept=1 zero=0 full=1 us=25',
    'Q4R_TRACK71 req=1 route=consensus width=1 rounds=1 mapped=1 pre_us=2 target_us=20 post_us=3 n0=0 n1=1 n2=0 n3=0 n4=0 n5=0',
    'Q4R_ROUND68 req=1 route=mixed width=3 rounds=1 kept=2 zero=0 full=0 us=48',
    'Q4R_TRACK71 req=1 route=mixed width=3 rounds=1 mapped=1 pre_us=5 target_us=40 post_us=3 n0=0 n1=0 n2=1 n3=0 n4=0 n5=0',
    'Q4R_DICT66 req=1 rows=2560 prompt=2558 text=2561 cuts=1 probes=2 matches=1 short=1 long=0 collisions=0 skipped=0 verified=1 offered=1 kept=1 repairs=0 cap=5 shadow=0 seed_us=2 search_us=1 mtp=0,0,1',
    'Q4R_DICT68 req=1 active=1 probes=2 agree=1 verified=1 offered=1 kept=1 misses=0 stopped=0 ambiguous=0 collisions=0',
    'Q4R_MIX67 req=1 enabled=1 shadow=0 after=0 adaptive=0 recycle=1 rejected=0 probes1=1 probes2=0 hits1=1 hits2=0 mixed=1 prefix=1 prefix_kept=1 reached=1 tail=2 kept=1 declines=0 shortened=0 direct_declines=0 confirmed=5 rejects=0 collisions=0 evicted=0 recycled=0 rejected_offers=0 layout_probes=0 layout_hits=0 repeats=0 cycles=0',
    'Q4R_END68 req=1 prompt=2560 cached=0 gen=6 draft=4 accepted=3 pp_us=1300000 tg_us=80 restores=0 replay=0 cancelled=0 truncated=0 media=0',
    'slot release: id 0 | task 1 | Q4R_END55 gen=6 drafted=4 accepted=3 verifies=2 restores=0 replay=0 cancelled=0 stream_through=6 stop=1']


class Tests(unittest.TestCase):
    def test_accounting(self):
        result = audit(['ignored private string'] + TRACE)
        self.assertNotIn('private', json.dumps(result))
        g = result['groups']['all']
        self.assertEqual((g['steps'], g['accepted'], g['dictionary_kept']), (5, 3, 2))
        self.assertEqual(g['phases'], dict(pre_us=7, target_us=60, post_us=6, outside_us=7))
        self.assertEqual(g['routes']['mixed_3']['us_per_step'], 16)

    def test_calibration_in_diagnostic_only(self):
        result = audit(TRACE[:-2] + [PLAN] + BLOCKS + TRACE[-2:])
        self.assertEqual(result['calibration_replies'], 1)
        self.assertEqual(result['groups']['text']['steps'], 5)
        self.assertEqual(result['scope'], 'diagnostic_including_calibration')

    def test_weighted(self):
        base = dict(draft=2, accepted=1, direct_kept=1, mixed_kept=0,
                    verification_rounds=1, phases=[], generated=3, tg_us=100000)
        self.assertEqual(group([base, dict(base, tg_us=300000)])['tps'], 10)

    def test_corruption(self):
        for before, after in [('source=2', 'source=1'), ('rows=4 replay', 'rows=3 replay'),
                              ('round=2', 'round=1'), ('stream_through=6', 'stream_through=5'),
                              ('prefix_kept=1', 'prefix_kept=0'), ('mapped=1', 'mapped=0'),
                              ('target_us=40', 'target_us=41'), ('tg_us=80', 'tg_us=72'),
                              ('stop=1', 'stop=0'), (PIN, '0' * 40)]:
            with self.subTest(field=before), self.assertRaises(ValueError):
                audit([s.replace(before, after) for s in TRACE])


if __name__ == '__main__':
    unittest.main()
