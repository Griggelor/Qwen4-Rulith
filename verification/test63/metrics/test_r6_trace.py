import json
import unittest
from r6_trace import summarize

SPAN='Q4R_SPAN63R6 phase=draft req=912397 round=1 rows=3 begin_us=12 end_us=40 status=0'
ROUND='Q4R_ROUND63 req=912397 round=1 source=1 offered=3 accepted=1 replay=0'
GRAPH='Q4R_GRAPH63R6 graph=8 sample=3 first_rows=1 experts=1 tick_us=23'
PRODUCT='Q4R_PRODUCT63R6 graph=8 sample=3 shape=MUL_MAT@262144/3072 count=1 raw_us=7.5'
GPU='Q4R_GPU62 sample=3 first_rows=1 invalid=0 limited=0 span_us=10.4'
HIP='Q4R_HIP63R6 route=sgemm_f32 k=6144 m=2048 patches=3328 lhs=0 rhs=0 dst=0 mmb_eligible=1 mmb=1 split=2 blas_override=0'

class Trace(unittest.TestCase):
    def test_numeric_only(self):
        r=summarize([GRAPH,PRODUCT,GPU,SPAN,ROUND,HIP])
        self.assertEqual(r['phases']['draft_source1_width3']['wall_us'],28)
        self.assertEqual(r['products'][0]['raw_us'],7.5)
        self.assertEqual(r['vision_dispatch']['mmb_eligible'],1)
        self.assertNotIn('912397',json.dumps(r))
    def test_no_assumption(self):
        for line in [ROUND.replace('replay=0','replay=1'),ROUND.replace('offered=3','offered=2'),'']:
            r=summarize([GRAPH,GPU,SPAN,line])
            self.assertFalse(r['phases'])
            self.assertEqual(r['discarded']['unattributed'],1)
        self.assertEqual(summarize([GPU])['discarded']['unpaired'],1)
        self.assertEqual(summarize([GRAPH,GPU.replace('invalid=0','invalid=1')])['discarded']['invalid'],1)
    def test_integrity(self):
        for lines in [[SPAN,SPAN],[GRAPH,GRAPH],[GRAPH,PRODUCT.replace('MUL_MAT','secret')],
                      [GRAPH,PRODUCT.replace('8 sample','9 sample')],[HIP.replace('6144','9216')]]:
            with self.assertRaises(ValueError):
                summarize(lines)
    def test_boundary_and_pp(self):
        pp=SPAN.replace('draft','target').replace('round=1','round=0')
        r=summarize([pp,GRAPH,GPU])
        self.assertEqual(r['phases']['prompt_target']['samples'],1)
        edge=summarize([pp,GRAPH.replace('23','40'),GPU])
        self.assertEqual(edge['discarded']['unattributed'],1)
    def test_bad_patch_not_first_large_finite(self):
        from vision_r4 import summary
        line='Q4R_PIXTRAL63R5 stage=down_out checked=1 elements=10240 max_abs=72000 above_f16=1 overflow_f16=1 nonfinite=2048 first_patch=0 first_nonfinite_patch=4'
        self.assertEqual(summary([line])['pixtral'][0]['first_nonfinite_patch'],4)
        self.assertEqual(summary([line[:-1]+'-1'])['counts']['malformed'],1)
    def test_flag_is_not_sample(self):
        r=summarize(['Q4R_OPTION63 key=Q4R_GPU62 inherited=0 matched=1'])
        self.assertEqual(r['discarded'],{})

    def test_expert_ordinal(self):
        exp='Q4R_EXPERT63 graph=8 ordinal=0 rows=4 u=16 valid=1 m1=4 m2=4 m3=4 m4=4 m5=0 m6=0 m7=0 m8=0'
        target=SPAN.replace('draft','target').replace('rows=3','rows=4')
        args=[GRAPH.replace('rows=1','rows=4'),GPU.replace('rows=1','rows=4'),target,ROUND]
        e,=summarize([exp,*args])['experts']
        self.assertEqual((e['phase'],e['ordinal'],e['repeat_routes']),('target_source1_width3',0,24))
        for bad in ['',exp.replace('u=16','u=17'),exp.replace('ordinal=0','ordinal=1'),exp.replace('valid=1','valid=0')]:
            r=summarize([bad,*args])
            self.assertFalse(r['experts'])
            self.assertEqual(r['discarded']['incomplete_experts'],1)
        with self.assertRaises(ValueError):
            summarize([exp,exp,*args])
        self.assertEqual(summarize([exp])['discarded']['unpaired_expert_graphs'],1)
