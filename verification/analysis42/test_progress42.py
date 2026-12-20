import unittest

from progress42 import intervals


def sample(task=1, gen=5, window=5, offered=6, kept=2, verified=2, us=400000):
    return (f'id  0 | task {task} | Q4R_DECODE_PROGRESS schema=1 ctx=100 pp=96 '
            f'gen={gen} drafted={offered} accepted={kept} verifies={verified} '
            f'window_tokens={window} window_us={us}')


class TestIntervals(unittest.TestCase):
    def test_prefill_once_and_deltas(self):
        rows = intervals([sample(), sample(1, 8, 3, 10, 3, 4, 200000),
                          'id 0 | task 1 | Q4R_REQUEST schema=1 gen=9 drafted=11 accepted=3 verifies=5'])
        self.assertTrue(rows[0]['complete'])
        first, second = rows[0]['windows']
        self.assertEqual((first['timed'], first['timed_tps']), (4, 10))
        self.assertEqual(second, dict(end_gen=8, window_us=200000, timed=3,
                                      drafts=4, accepted=1, verifies=2,
                                      timed_tps=15, ms_per_verify=100))

    def test_reset_after_cancel_and_privacy(self):
        rows = intervals(['unrelated', 'private ' + sample(713), sample(991)])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], rows[1])
        self.assertFalse(rows[0]['complete'])
        self.assertNotIn('private', str(rows))
        self.assertNotIn('713', str(rows))

    def test_invalid_steps(self):
        for line in (sample(window=4), sample(kept=7), sample(us=0),
                     sample() + ' gen=5', sample().replace('id  0', 'id 1')):
            with self.assertRaises(ValueError):
                intervals([line])
        with self.assertRaises(ValueError):
            intervals([sample(), sample()])


if __name__ == '__main__':
    unittest.main()
