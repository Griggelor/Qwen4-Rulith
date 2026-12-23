import unittest
import r6_decode as r

ROUND = 'Q4R_ROUND36 source=mtp width=3 rounds=4 offered=12 kept=4 through_us=10 reached=4,2,1 hit=2,1,1\n'
REQUEST = 'Q4R_REQUEST ctx=108 cached=100 pp=0 gen=9 drafted=12 accepted=4 verifies=4 gen_ms=40\n'

class DecodeTests(unittest.TestCase):
    def test_prefix_and_break_even(self):
        x = r.summarize([ROUND, REQUEST])['total']
        self.assertEqual((x['Y'], x['C_ms'], x['not_accepted']), (2, 10, 8))
        self.assertEqual([d['hit_per_round'] for d in x['depths']], [.5,.25,.25])
        self.assertEqual([w['break_even_ms'] for w in x['prefix_projection']], [5,7.5,8.75,10])
    def test_guards(self):
        for lines in ([ROUND], [REQUEST], [ROUND.replace('reached=4,2,1','reached=4,3,1'), REQUEST],
                      [ROUND, REQUEST.replace('accepted=4','accepted=3')],
                      [ROUND, ROUND, REQUEST], [ROUND, REQUEST.replace('gen_ms=40','gen_ms=nan')]):
            with self.subTest(lines=lines), self.assertRaises((ValueError, KeyError)):
                r.summarize(lines)
    def test_zero_reached_and_missing_gpu(self):
        line = ROUND.replace('kept=4','kept=0').replace('reached=4,2,1','reached=4,0,0').replace('hit=2,1,1','hit=0,0,0')
        req = REQUEST.replace('accepted=4','accepted=0').replace('gen=9','gen=5').replace('ctx=108','ctx=104')
        result = r.summarize([line, req])
        self.assertIsNone(result['total']['depths'][1]['hit_given_reached'])
        self.assertEqual(result['gpu_by_observed_shape'], [])
    def test_gpu_invalid_discarded_and_shape(self):
        gpu = 'Q4R_GPU62 first_rows=4 nodes=9 invalid=0 limited=0 span_us=1000 head_us=100 index_us=50 topk_us=20 moe_us=30 w1_us=10 w2_us=20\n'
        x = r.summarize([gpu, gpu.replace('invalid=0','invalid=1'), ROUND, REQUEST])
        self.assertEqual(x['gpu_discarded'], 1)
        self.assertEqual(x['gpu_by_observed_shape'][0]['median_ms']['span'], 1)

if __name__ == '__main__': unittest.main()
