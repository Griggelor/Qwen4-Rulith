import json
import unittest
from vision_r4 import summary

class RangeLog(unittest.TestCase):
    def test_graph(self):
        r=summary(['Q4R_PIXTRAL63R5 stage=graph backend=ROCm0 grid_x=32 grid_y=26 layers=30 weight=1 lhs=0 rhs=0',
                   'Q4R_PIXTRAL63R5 stage=down_in checked=1 elements=1024 max_abs=1.62e+05 above_f16=5 overflow_f16=4 nonfinite=0 first_patch=6',
                   'Q4R_PIXTRAL63R5 stage=down_out checked=1 elements=512 max_abs=65505 above_f16=1 overflow_f16=0 nonfinite=0 first_patch=-1'])
        self.assertEqual(len(r['pixtral']),3)
        self.assertEqual(r['pixtral'][0]['backend'],'hip')
        self.assertEqual(r['pixtral'][1]['max_abs'],162000)
        self.assertFalse(r['pixtral'][2]['overflow_f16'])

    def test_unchecked(self):
        r=summary(['Q4R_PIXTRAL63R5 stage=down_out checked=0'])
        self.assertEqual(r['counts']['down_out_unchecked'],1)
        self.assertFalse(r['pixtral'])

    def test_invalid(self):
        r=summary(['Q4R_PIXTRAL63R5 stage=down_in checked=1 elements=128 max_abs=1 above_f16=1 overflow_f16=2 nonfinite=0 first_patch=7',
                   'Q4R_PIXTRAL63R5 stage=private',
                   'Q4R_PIXTRAL63R5 stage=down_in checked=1 elements=128 max_abs=1e999 above_f16=0 overflow_f16=0 nonfinite=0 first_patch=-1'])
        self.assertEqual(r['counts']['malformed'],3)
        self.assertNotIn('private',json.dumps(r))
        self.assertFalse(r['pixtral'])
