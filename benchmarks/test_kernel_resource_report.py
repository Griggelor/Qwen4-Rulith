import unittest
from kernel_resource_report import parse,identify,MMVQ,QSA,FIELDS

def symbol_map():
    v={"original":"_Z30qsa_expand_complete_blocks_512PKc",
       "grouped":"_Z11grouped_512PKc","ranked":"_Z10ranked_512PKc",
       "quantize":"_ZN12q4r_upstreamL13quantize_q8_1E",
       "original_plan":"_ZN12q4r_upstreamL17q4r_q8_reuse_planE",
       "native_unfused_r4":"_ZN12q4r_upstreamL17mul_mat_vec_q_moeILNS_9ggml_typeE0ELi4ELb0EE",
       "native_fused_r2":"_ZN12q4r_upstreamL17mul_mat_vec_q_moeILNS_9ggml_typeE0ELi2ELb1EE"}
    for c in (2,4):
        v[f"original_narrow_{c}"]=f"_ZN12q4r_upstreamL24q4r_q8_reuse_plan_narrowILi{c}EE"
    for c in (2,4,8):
        for w,compact in ((3,0),(1,0),(1,1),(2,0),(2,1)):
            v[f"mask_{c}_{w}_{compact}"]=f"_Z9mask_planILi{c}ELi{w}ELb{compact}EE"
        for fused in (0,1):
            v[f"reuse_{c}_{fused}"]=f"_ZN12q4r_upstreamL17q4r_q8_reuse_mmvqILb{fused}ELi{c}ELi8EE"
            v[f"compact_{c}_{fused}"]=f"_Z12compact_mmvqILi{c}ELb{fused}EE"
    return v

def fixture(kind):
    rows=[];syms=symbol_map()
    for key in sorted(QSA if kind=="qsa" else MMVQ):
        prefix="2026-12-11T21:19:14.050Z D:/private/path/probe.cu:26:0: "
        rows.append(prefix+"Function Name: "+syms[key])
        for f in FIELDS:rows.append(prefix+"    "+f+": "+("False" if f=="Dynamic Stack" else "16"))
    return rows

class KernelResourceTests(unittest.TestCase):
    def test_exact_kernel_sets(self):
        for kind,n in (("qsa",3),("mmvq",33)):
            r=parse(fixture(kind),kind)
            self.assertEqual(len(r["kernels"]),n)
            self.assertNotIn("private/path",str(r))
        self.assertEqual({identify(s) for s in symbol_map().values()},QSA|MMVQ)
    def test_missing_duplicate_mixed_bad_fields(self):
        a=fixture("qsa")
        for bad in (a[:-1],a[1:],a+a[:9],a+fixture("mmvq"),
                    a[:2]+[a[1]]+a[2:],a[:1]+[a[1].replace(": 16",": -1")]+a[2:],
                    a[:1]+[a[1].replace("TotalSGPRs","VGPRs")]+a[2:],
                    [a[0].replace("_Z11grouped_512","_Z11unknown_512")]+a[1:]):
            with self.assertRaises(ValueError):parse(bad,"qsa")
