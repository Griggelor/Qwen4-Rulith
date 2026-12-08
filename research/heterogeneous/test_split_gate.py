import copy
import unittest
from split_gate import evaluate, IDENTITY

def fixture():
    e={k:"a"*64 for k in IDENTITY}
    e.update(schema=1,architecture="gfx1151",npu_arch="XDNA2",weight_type="Q8_0",
             arithmetic="baseline_bitwise",weight_codes_unchanged=True,mode="prefill",
             split_axis="output_columns",m=512,k=2048,n=4096,npu_columns=1024,
             gpu_range=[0,3072],npu_range=[3072,4096],
             gpu_visible_output=True,coherence_checked=True,separate_output_owners=True,
             synchronization_checked=True,no_context_switch=True,no_faults=True,
             peak_extra_bytes=32*1024**2,extra_byte_budget=64*1024**2)
    e["runs"]=[dict(fault=False,baseline_ms=10+i*.1,split_ms=8+i*.1,
                    baseline_output_sha256="b"*64,split_output_sha256="b"*64,
                    stages_ms={"pack":.2,"submit":.1,"gpu":7,"npu":6,"sync":.1,"join":.3})
               for i in range(5)]
    return e

class SplitTests(unittest.TestCase):
    def test_candidate(self):
        e=fixture()
        self.assertEqual(evaluate(e)["state"],"HARDWARE_FOLLOWUP_ONLY")
    def test_guardrails(self):
        bad=[("arithmetic","int16_rescale"),("weight_codes_unchanged",False),
             ("mode","decode"),("split_axis","K"),("m",64),("k",33),("npu_columns",100),
             ("gpu_range",[0,4096]),("npu_range",[0,1024]),("coherence_checked",False),
             ("no_faults",False),("peak_extra_bytes",2**30),("extra_byte_budget",2**30),
             ("driver_sha256","not a hash"),("runs",[]),("npu_arch","unknown")]
        for k,v in bad:
            with self.subTest(k=k):
                e=fixture();e[k]=v
                self.assertEqual(evaluate(e)["state"],"BLOCKED")
        for field,value in (("split_output_sha256","c"*64),("fault",True),
                            ("split_ms",float("nan")),("baseline_ms",-1),("stages_ms",{})):
            e=fixture();e["runs"][0][field]=value
            self.assertEqual(evaluate(e)["state"],"BLOCKED")
    def test_slow_or_tail_regression(self):
        e=fixture()
        for r in e["runs"]:r["split_ms"]=r["baseline_ms"]*.99
        self.assertEqual(evaluate(e)["state"],"REJECT_PERFORMANCE")
        e=fixture();e["runs"][-1]["split_ms"]=30
        self.assertEqual(evaluate(e)["state"],"REJECT_PERFORMANCE")
    def test_no_hidden_split_or_nondeterminism(self):
        e=fixture();e["runs"][-1]["split_output_sha256"]="c"*64
        e["runs"][-1]["baseline_output_sha256"]="c"*64
        self.assertEqual(evaluate(e)["state"],"BLOCKED")
        e=fixture();e["runs"][0]["stages_ms"]["npu"]=0
        self.assertEqual(evaluate(e)["state"],"BLOCKED")
        e=fixture();e["runs"][0]["stages_ms"]["gpu"]=100
        self.assertEqual(evaluate(e)["state"],"BLOCKED")
if __name__=="__main__":
    unittest.main()
