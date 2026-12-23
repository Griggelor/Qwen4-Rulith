"""Synthetic release markers. No model or user logs needed."""
import json
import unittest
from field66 import summarize

RUN = """PRIVATE query answer and path
Q4R_WIDTH66 split_q8=1 auto=1 admitted=1 rollback=5 fixed=0
Q4R_WIDTH66 req=123456 eligible=1 media=1 sampled=1 seeded=0
Q4R_ADMIT66 req=123456 dict=1 shadow=0 media=1 sampled=1 seeded=0
Q4R_IMAGE64 req=123456 event=batch idx=0 chunks=1 gpu=1 rescued=0 ok=1 total_us=101
Q4R_GRAPH63R6 sample=1 graph=1 tick_us=15 first_rows=1
Q4R_GPU62 sample=1 nodes=55 first_rows=1 head_us=3.00 span_us=4.00 invalid=0 limited=0
Q4R_SPAN63R6 phase=draft req=123456 round=1 rows=2 begin_us=10 end_us=20 status=0
Q4R_ROUND63 req=123456 round=1 offered=2 accepted=1 following=2 source=1 rows=3 replay=0
Q4R_ROUND63 req=123456 round=2 offered=5 accepted=4 following=5 source=2 rows=6 replay=0
Q4R_ROUND63 req=123456 round=3 offered=0 accepted=0 following=1 source=0 rows=1 replay=0
Q4R_END64 req=123456 rounds=3 guard_us=108 cancelled=0 truncated=0
Q4R_DICT66 req=123456 rows=30 prompt=29 text=36 cuts=1 probes=3 matches=2 short=1 long=1 collisions=1 skipped=1 verified=1 offered=5 kept=4 repairs=0 cap=5 shadow=0 seed_us=2 search_us=1 mtp=0,1,0
Q4R_PERF66 req=123456 phase=pp batches=2 rows=30 outputs=1 guard_us=100 nextn_us=95 hidden_us=3 logits_us=1 other_us=1 dense=0 saved_getters=0 no_output=1
Q4R_PERF66 req=123456 phase=tg batches=3 rows=10 outputs=10 guard_us=8 nextn_us=2 hidden_us=1 logits_us=4 other_us=1 dense=1 saved_getters=1 no_output=0
Q4R_END55 gen=9 drafted=7 accepted=5 verifies=2 restores=0 replay=0 cancelled=0
"""


class Field(unittest.TestCase):
    def test_complete(self):
        data = summarize(RUN.splitlines())
        self.assertEqual(data['guard']['pp']['nextn_us'],95)
        self.assertEqual(data['media']['image']['dict_kept'],4)
        self.assertEqual(data['media']['image']['image_gpu'],1)
        self.assertEqual(data['totals']['gen'],9)
        self.assertEqual([x['width'] for x in data['widths']], [0,2,5])
        self.assertEqual(data['gpu_readbacks']['samples'][0]['head_percent'],75.0)
        self.assertNotIn('PRIVATE',json.dumps(data))
        self.assertNotIn('123456',json.dumps(data))

    def test_optional_timing(self):
        logs=RUN+"""Q4R_ROUND36 source=mtp width=2 rounds=1 offered=2 kept=1 through_us=9000
Q4R_ROUND36 source=lookup width=5 rounds=1 offered=5 kept=4 through_us=20000
Q4R_ROUND36 source=target width=0 rounds=1 offered=0 kept=0 through_us=6000
"""
        data=summarize(logs.splitlines())['through_verification']
        self.assertEqual([x['ms_per_following'] for x in data],[6.,4.5,4.])
        for old,new in [('kept=1 through','kept=2 through'),('source=lookup','source=mtp'),
                        ('Q4R_ROUND36 source=target','missing')]:
            with self.assertRaises(ValueError):
                summarize(logs.replace(old,new).splitlines())

    def test_inconsistent(self):
        for old,new in [('mtp=0,1,0','mtp=0,0,1'),('kept=4','kept=3'),('verified=1','verified=0'),
                        ('other_us=1','other_us=0'),('guard_us=108','guard_us=107'),('rounds=3','rounds=2'),
                        ('verifies=2','verifies=1'),('gen=9','gen=8'),('replay=0','replay=1'),
                        ('truncated=0','truncated=1'),('cancelled=0','cancelled=1'),
                        ('saved_getters=1','saved_getters=3'),('round=3','round=2'),
                        ('Q4R_ADMIT66','missing'),('Q4R_PERF66','missing'),('Q4R_END55','missing'),
                        ('Q4R_END64','missing'),('Q4R_DICT66','missing'),('Q4R_WIDTH66','missing')]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                summarize(RUN.replace(old,new).splitlines())

    def test_invalid_gpu(self):
        for old,new in [('tick_us=15','tick_us=10'),('head_us=3','head_us=5'),
                        ('invalid=0','invalid=1'),('Q4R_GPU62','missing')]:
            self.assertFalse(summarize(RUN.replace(old,new).splitlines())['gpu_readbacks']['samples'])

    def test_baseline(self):
        baseline=[l for l in RUN.splitlines() if '66 ' not in l]
        self.assertEqual(summarize(baseline,True)['totals']['requests'],1)
        with self.assertRaises(ValueError):
            summarize(baseline)
        with self.assertRaises(ValueError):
            summarize(RUN.splitlines(),True)

    def test_empty_or_multiple_runs(self):
        for lines in ([], (RUN+RUN).splitlines()):
            with self.assertRaises(ValueError):
                summarize(lines)


if __name__ == '__main__':
    unittest.main()
