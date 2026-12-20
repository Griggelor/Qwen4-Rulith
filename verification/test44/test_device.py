import json
import unittest
from device import analyze

BUILD='Q4R_TEST44 engine=e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944 build='+'f'*40
REQUEST='Q4R_REQUEST schema=1 ctx=2064 cached=10 pp=2048 gen=7 drafted=4 accepted=2 verifies=3 pp_ms=4000.000 gen_ms=240.000 clone_kept=0 clone_skipped=2 restores=0'
STEP='Q4R_STEP44 begin=17 device=0 op=MUL_MAT name=private type=f32 ne=128,7359,1,1'
MASK='Q4R_MASK44 rows=256 ops=1 input_bytes=2048 expanded_bytes=131072 fa_gpu=3 fa_cpu=0 fa_other=0 full=1'


class Report(unittest.TestCase):
    def test_device(self):
        r=analyze([BUILD, 'Q4R_OPTIONS44 key=Q4R_MUSE_MASK44 state=1',
                   'Q4R_MEMORY43 model=muse active=0 limit=2048 requested_batch=4096 requested_ubatch=4096 batch=4096 ubatch=4096 ctx=8192',
                   MASK, 'Q4R_MASK44_LAUNCH device=0 kv=256 queries=256',
                   'GLIM_WIDE44 GLIM_ROUTE_12_6656_19968_4096 rows=4096 tile=2048 weight_conversions=1',
                   'Q4R_ROUND36 source=lookup width=4 rounds=1 offered=4 kept=2 through_us=21',
                   'Q4R_COPY42 cap=7 wide=1 wide_draft=4 wide_keep=2',REQUEST])
        self.assertFalse(r['exclude_timing'])
        self.assertEqual(r['requests'][0]['decode_tps'],25)
        self.assertEqual(r['requests'][0]['prefill_tps'],512)
        self.assertEqual(r['requests'][0]['sources']['lookup_kept'],2)
        self.assertEqual(r['launch_markers'],dict(muse_mask=1,muse_wide_4096=1))
        self.assertEqual(r['batches'][0]['ubatch'],4096)

    def test_fault(self):
        r=analyze([BUILD,STEP,'Q4R_STEP44 done=17 last=21 device=0',STEP.replace('17','22')])
        self.assertNotIn('private',json.dumps(r))
        self.assertTrue(r['exclude_timing'])
        self.assertEqual(r['last_completed']['last'],21)
        self.assertEqual(r['last_unfinished']['begin'],22)

    def test_host(self):
        def host(phase,n):
            return f'Q4R_HOST43 phase={phase} valid=6 working=100 private={n} faults=1 read={n} written=0 ckpt_bytes=1'
        r=analyze([BUILD,host('prompt',4),host('first',10),'Q4R_PREFILL43 mode=fenced_host',REQUEST])
        self.assertTrue(r['exclude_timing'])
        self.assertEqual(r['requests'][0]['prefill_host_delta']['read'],6)

    def test_invalid(self):
        for invalid in [[],[BUILD,BUILD],[BUILD,MASK.replace('131072','127')],[BUILD,'Q4R_STEP44 done=4 last=4 device=0']]:
            self.assertRaises((KeyError,ValueError),analyze,invalid)


if __name__=='__main__':
    unittest.main()
