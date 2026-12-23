import json
import unittest
from vision_r4 import summary

class VisionLog(unittest.TestCase):
    def test_retry(self):
        s=summary("""CLIP using ROCm0 backend
Q4R_ROUTE63R3 split=1 grouped_requested=1
Q4R_VISION63R4 stage=predecode route=gpu rows=857 width=128 ok=0 first_bad_row=3 col=2 nan=3 inf=0
CLIP using CPU backend
Q4R_VISION63R4 stage=predecode route=cpu_retry rows=857 ok=1
Q4R_VISION63R4 stage=retry chunks=1 ok=1 sticky=1 us=4567
Q4R_IMAGE57 phase=decode rows=857 pos_start=0 status=0
Q4R_NANO_PREFILL62 dispatch=1
Q4R_END55 gen=28""".splitlines())
        self.assertEqual(s['failures'][0]['row'],3)
        self.assertEqual(s['retry_events'],[dict(chunks=1,ok=1,us=4567)])
        self.assertEqual(s['backends'],dict(hip=1,cpu=1))
        self.assertEqual(s['rows'],dict(cpu_retry_checked=857,target_status_ok=857))
        self.assertEqual(s['dispatch'],dict(NANO_PREFILL62=1))

    def test_interrupted(self):
        s=summary("""Q4R_VISION63R4 stage=reject idx=0 before_target=1
Q4R_ROUTE63R3 split=1 grouped_requested=1
Q4R_END55 gen=0
Q4R_VISION63R4 stage=retry chunks=2 ok=0 sticky=0 us=22""".splitlines())
        self.assertEqual(s['counts'],dict(rejected_before_target=1,end_no_output=1))
        self.assertFalse(s['dispatch'])
        self.assertFalse(s['rows'])
        self.assertEqual(s['grouped_requested'],[1])

    def test_no_echo(self):
        s=summary(['CLIP using PrivateName backend',
                   'Q4R_VISION63R4 stage=predecode route=PrivateName rows=0 ok=1',
                   'Q4R_VISION63R4 stage=retry chunks=2 ok=1 sticky=1 us=PrivateName'])
        self.assertEqual(s['counts']['malformed'],2)
        self.assertNotIn('PrivateName',json.dumps(s))
