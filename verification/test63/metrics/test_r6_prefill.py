import unittest
from r6_prefill import analyze, coverage, stamp

class PrefillTests(unittest.TestCase):
    def test_complete_text_final_carry(self):
        x = analyze(['0.00.000.000 I slot | new prompt, task.n_tokens = 5',
                     '0.00.001.000 I cached n_tokens = 2, memory_seq_rm [2, end)',
                     'Q4R_HIDDEN63R3 phase=text rows=3 start=2 last=4 ok=1',
                     '0.00.004.000 I Q4R_CARRY63R3 phase=text expected=4 actual=4 equal=1',
                     '0.00.005.000 I Q4R_REQUEST cached=2 pp=3 pp_ms=4',
                     'Q4R_HIDDEN63R3 phase=text rows=1 start=2 last=2 ok=1'])['requests'][0]
        self.assertEqual(x['coverage']['status'], 'complete')
        self.assertEqual(x['intervals'][0]['effective_pp_per_s'], 1000)
        self.assertTrue(x['counter_consistent'])
        self.assertIsNone(x['ttft_ms'])
        self.assertEqual(len(x['blocks']), 1)

    def test_image_retry_not_double_counted(self):
        x = analyze(['0.00.000.000 I new prompt, task.n_tokens = 4',
                     '0.00.001.000 I cached n_tokens = 0, memory_seq_rm [0, end)',
                     '0.00.002.000 I Q4R_IMAGE57 phase=encode us=100 status=0',
                     'Q4R_VISION63R4 stage=predecode route=gpu ok=0',
                     'Q4R_VISION63R4 stage=predecode route=cpu_retry ok=1',
                     'Q4R_VISION63R4 stage=retry us=300 ok=1 sticky=1',
                     'Q4R_HIDDEN63R3 phase=image rows=2 start=0 last=1 ok=1',
                     '0.00.003.000 I Q4R_IMAGE57 phase=decode us=100 rows=2 pos_end=2 status=0',
                     'Q4R_HIDDEN63R3 phase=text rows=2 start=2 last=3 ok=1',
                     '0.00.005.000 I Q4R_CARRY63R3 phase=text expected=3 equal=1'])['requests'][0]
        self.assertEqual(x['image_encodes'][0]['route'], 'gpu')
        self.assertEqual(x['retries'][0]['us'], 300)
        self.assertEqual(x['intervals'][0]['phase'], 'mixed_or_image')
        self.assertIsNone(x['intervals'][0]['effective_pp_per_s'])
        self.assertEqual(x['intervals'][1]['effective_pp_per_s'], 1000)
        self.assertEqual(x['coverage']['status'], 'complete')

    def test_gaps_duplicates_and_outside(self):
        bs = [{'start': 0, 'end': 3}, {'start': 2, 'end': 4}, {'start': 5, 'end': 7}]
        self.assertEqual(coverage(bs, 1, 6), {'status':'incomplete','gap_rows':1,'overlap_rows':1,'outside_rows':2})
        self.assertEqual(coverage([], None, 5)['status'], 'unknown')

    def test_incomplete_bad_and_missing_time(self):
        x = analyze(['new prompt, task.n_tokens = 2', 'cached n_tokens = 0, memory_seq_rm [0, end)',
                     'Q4R_HIDDEN63R3 phase=text rows=4 start=0 last=1 ok=1',
                     'Q4R_REQUEST cached=0 pp=2 pp_ms=0'])['requests'][0]
        self.assertEqual(x['coverage']['status'], 'unknown')
        self.assertIsNone(x['server_pp_per_s'])
        self.assertFalse(x['intervals'])
        self.assertIsNone(stamp('missing timestamp'))

    def test_image_resets_anchor_and_missing_block(self):
        x = analyze(['0.00.000.000 I new prompt, task.n_tokens = 4',
                     '0.00.001.000 I cached n_tokens = 0, memory_seq_rm [0, end)',
                     'Q4R_HIDDEN63R3 phase=text rows=1 start=0 last=0 ok=1',
                     '0.00.002.000 I cached n_tokens = 2, memory_seq_rm [2, end)'])['requests'][0]
        self.assertEqual(x['coverage']['gap_rows'], 3)
        self.assertIsNone(x['intervals'][0]['effective_pp_per_s'])

if __name__ == '__main__':
    unittest.main()
