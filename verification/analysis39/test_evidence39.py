import json,unittest
import evidence39 as e
req='Q4R_REQUEST cached=0 pp=100 pp_ms=400 gen=3 gen_ms=40 drafted=0 accepted=0 verifies=0 restores=0'
cap='Q4R_MUSE39_LIMIT raw_runtime=3 runtime=4 raw_table=3 table=4 sync=1 runtime_updated=0 adaptive=1 chosen=4'
class Evidence(unittest.TestCase):
    def test_denominators(self):
        r=e.analyze([req,req.replace('cached=0','cached=2000'),req.replace('pp_ms=400','pp_ms=100')])
        self.assertEqual(r['observations39']['cold']['new_tps'],400)
        self.assertEqual(r['observations39']['warm']['new_tps'],250)
        self.assertEqual(r['observations39']['cold']['decode_tps'],50)
    def test_caps(self):
        self.assertEqual(e.analyze([cap,req])['malformed'],0)
        for x in ('runtime_updated=1','sync=0','chosen=5'):
            k=x.split('=')[0]
            old=next(f for f in cap.split() if f.startswith(k+'='))
            self.assertTrue(e.analyze([cap.replace(old,x),req])['exclude_timing39'])
    def test_privacy(self):
        trace='Q4R_GRAPH_REUSE39 family=muse draft=0 rows=128 outputs=0 reused=0 reason=private'
        s=e.analyze([trace,'GPU_TIMELINE: [2048 rows] 1 graphs, a graph: span 5 us, dispatches 2, their sum 3 us','Q4R_NANO39 reason=520',req])
        self.assertTrue(s['exclude_timing39'])
        self.assertNotIn('private',json.dumps(s))
        self.assertEqual(s['requests'][0]['events39'][0]['blocked'],['config','prefix'])
        self.assertEqual(s['observations39']['timelines'][0]['rows'],2048)
    def test_incomplete(self):
        self.assertTrue(e.analyze([req,'Q4R_NANO39 reason=0'])['incomplete'])
    def test_device_class_and_progress(self):
        rows=['GPU_TIMELINE: [2048 rows] 1 graphs, a graph: span 5 us, dispatches 2, their sum 3 us',
              'GPU_TIMELINE:   MUL_MAT@19968/6656 (fused) {private} x[2048,1,1]    2 x   3.0 us    1.50 us each  100.0%',
              'prompt processing, n_tokens = 4096, progress = 0.3, t =  4.77 s / x',
              'prompt processing, n_tokens = 6144, progress = 0.6, t =  9.56 s / x',req]
        s=e.analyze(rows)
        self.assertNotIn('private',json.dumps(s))
        tl=s['observations39']['timelines'][0]
        self.assertTrue(tl['balanced'])
        self.assertEqual(tl['by_class']['muse_ffn']['us'],3)
        self.assertEqual(s['requests'][0]['progress39'],[dict(delta_tokens=2048,delta_s=4.79)])
        self.assertFalse(e.analyze(rows[:1]+[req])['observations39']['timelines'][0]['balanced'])
    def test_native_mixed_source_contract(self):
        rows=['Q4R_MUSE35 admitted=1', 'Q4R_MUSE35 block_rows=5',
              'Q4R_MUSE36 required=1 active=1 history_skip=1 max=4',
              'Q4R_MUSE_CHAT39 enabled=1 sampled=1 shadow=0',
              'Q4R_ROUND36 source=lexicon width=1 rounds=1 offered=1 kept=1 through_us=20 reached=1,0,0 hit=1,0,0',
              'Q4R_ROUND36 source=dflash2 width=3 rounds=1 offered=3 kept=1 through_us=70 reached=1,1,0 hit=1,0,0',
              'Q4R_TOTAL36 rounds=2 verified_yield=4 timed=4 second=1 recovered=0 longer=0',
              'Q4R_CHAT37 lex=1 phrase=1 shadow=0 lex_search=2 lex_match=1 lex_verified=1 lex_draft=1 lex_keep=1 phrase_search=1 phrase_match=0 phrase_verified=0 phrase_draft=0 phrase_keep=0 repairs=0 search_us=2 updates=4 collisions=0 skipped=0',
              'Q4R_REQUEST cached=0 pp=7 pp_ms=20 gen=5 gen_ms=100 drafted=4 accepted=2 verifies=2 restores=0']
        def confirmed(log): return e.analyze(log)['requests'][0]['muse_chat_verified39']
        self.assertTrue(confirmed(rows))
        self.assertFalse(confirmed(rows[:3]+rows[4:]))
        self.assertFalse(confirmed(rows[:-1]+[rows[-1].replace('accepted=2','accepted=3')]))
        self.assertFalse(confirmed([line.replace('shadow=0','shadow=1') for line in rows]))
