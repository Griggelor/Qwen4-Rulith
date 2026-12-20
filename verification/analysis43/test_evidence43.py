"""Synthetic markers, no user text or paths."""
import json
import unittest

from evidence43 import analyze
from test_evidence42 import WIDE, MARKER

LIMIT = 'Q4R_COPY43 stage=limit max=7 configured=3 initialized=3 runtime=3 table=3 outputs=8 cap=7'
RESERVE = 'Q4R_COPY43 stage=reserve model=3 outputs=8 rollback=7'
LOG = [RESERVE, WIDE[0].replace('requested=7 initialized=7','requested=3 initialized=3'),
       *WIDE[1:3], LIMIT, *WIDE[3:]]
BATCH = 'Q4R_MEMORY43 model=muse active=1 limit=2048 requested_batch=4096 requested_ubatch=4096 batch=2048 ubatch=2048 ctx=262144'
HOST = 'Q4R_HOST43 schema=1 phase={} valid={} available=7000 working=6000 private=8000 faults=72 read={} written=40 ckpt_bytes=1 ckpts=1'
PAUSE = 'Q4R_PAUSE43 schema=1 offered=8 first=2 pauses=1 skipped=0 probes=0 copies=1 remaining=16'


class Device(unittest.TestCase):
    def test_limit_with_smaller_model(self):
        report=analyze(LOG)
        self.assertFalse(report['exclude_timing'])
        self.assertEqual(report['requests'][0]['exact_kept'],4)
        self.assertEqual(report['requests'][0]['copy']['wide'],1)

    def test_bad_limit(self):
        for bad in (LIMIT.replace('outputs=8','outputs=7'),LIMIT.replace('table=3','table=0'),
                    LIMIT.replace('configured=3','configured=2'),LIMIT.replace('cap=7','cap=5')):
            with self.assertRaises(ValueError):
                analyze([bad if x==LIMIT else x for x in LOG])
        with self.assertRaises(ValueError):
            analyze([x for x in LOG if x!=LIMIT])

    def test_bad_position_accounting(self):
        with self.assertRaises(ValueError):
            analyze([MARKER.replace('wide_keep=4','wide_keep=3') if x==MARKER else x for x in LOG])

    def test_batch_and_privacy(self):
        report=analyze([BATCH, 'private text',*LOG])
        self.assertEqual(report['memory'][0]['batch'],2048)
        self.assertNotIn('private text',json.dumps(report))
        with self.assertRaises(ValueError):
            analyze([BATCH.replace(' batch=2048',' batch=4096'),*LOG])

    def test_snapshot_pair(self):
        for valid in (7,3):
            markers=[HOST.format('prompt',7,20), HOST.format('checkpoint',7,50),
                     HOST.format('first',valid,70),HOST.format('end',7,90)]
            delta=analyze(markers+LOG)['requests'][0]['prefill_delta']
            self.assertEqual(delta.get('read'),50 if valid==7 else None)
            self.assertEqual(delta['private'],0)
        with self.assertRaises(ValueError):
            analyze(markers[1:]+LOG)

    def test_fenced(self):
        phase='Q4R_PREFILL43 phase=drafter_loop mode=fenced_host rows=2048 loop_us=41 gather_us=5'
        self.assertTrue(analyze([phase,*LOG])['exclude_timing'])
        self.assertFalse(analyze([phase.replace('fenced_host','submit_host'),*LOG])['exclude_timing'])
        with self.assertRaises(ValueError):
            analyze([phase.replace('loop_us=41','loop_us=2'),*LOG])

    def test_pause(self):
        with self.assertRaises(ValueError):
            analyze([*LOG,PAUSE.replace('remaining=16','remaining=12')])
        with self.assertRaises(ValueError):
            analyze([*LOG,PAUSE.replace('skipped=0','skipped=1').replace('remaining=16','remaining=15')])

    def test_completed_pause(self):
        complete=[
            'Q4R_ROUND36 source=target width=0 rounds=16 offered=0 kept=0 through_us=20 reached=0,0,0 hit=0,0,0',
            'Q4R_ROUND36 source=dflash2 width=2 rounds=8 offered=16 kept=2 through_us=12 reached=8,2,0 hit=2,0,0',
            'Q4R_TOTAL36 rounds=24 verified_yield=26 timed=26 second=0 recovered=0 longer=0',
            'Q4R_REQUEST cached=0 pp=101 pp_ms=404 gen=27 gen_ms=100 drafted=16 accepted=2 verifies=8 restores=0',
            'Q4R_PAUSE43 schema=1 offered=8 first=2 pauses=1 skipped=16 probes=0 copies=0 remaining=0']
        r=analyze(complete)['requests'][0]
        self.assertEqual((r['target_rounds'],r['model_first'],r['model_rounds']),(16,2,8))
        with self.assertRaises(ValueError):
            analyze(complete[:-1]+[complete[-1].replace('offered=8','offered=9')])

    def test_cache(self):
        auto='Q4R_CACHE43 schema=1 active=1 requested=8192 effective=2048 explicit=0 ckpt_auto=1'
        explicit=auto.replace('explicit=0','explicit=1')
        self.assertEqual(analyze([auto,*LOG])['cache']['effective'],2048)
        with self.assertRaises(ValueError):
            analyze([explicit,*LOG])
        self.assertEqual(analyze([explicit.replace('8192','-1').replace('2048','-1'),*LOG])['cache']['effective'],-1)
        with self.assertRaises(ValueError):
            analyze([auto,HOST.format('ready',7,0),*LOG])

    def test_duplicate_and_orphan(self):
        with self.assertRaises(ValueError):
            analyze([*LOG,LIMIT])
        with self.assertRaises(ValueError):
            analyze([*LOG,PAUSE,PAUSE])
        with self.assertRaises(ValueError):
            analyze(LOG[:-1])


if __name__=='__main__':
    unittest.main()
