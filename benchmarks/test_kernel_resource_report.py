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

    def test_actual_sanitized_compiler_remarks(self):
        from pathlib import Path
        root=Path(__file__).resolve().parent/"fixtures"
        q=parse((root/"kernel_resources_qsa_7d5e415.txt").read_text(encoding="utf-8").splitlines(),"qsa")["kernels"]
        m=parse((root/"kernel_resources_mmvq_7d5e415.txt").read_text(encoding="utf-8").splitlines(),"mmvq")["kernels"]
        self.assertEqual([q[k]["lds_bytes_per_block"] for k in ("original","grouped","ranked")],[2048,2048,11300])
        self.assertEqual(m["original_plan"]["lds_bytes_per_block"],40960)
        self.assertEqual(m["mask_8_2_1"]["lds_bytes_per_block"],43264)
        self.assertEqual(m["compact_8_1"]["sgpr"],96)
        self.assertEqual(m["reuse_8_1"]["sgpr"],69)
        self.assertTrue(all(not r["scratch_bytes_per_lane"] and not r["sgpr_spill"] and not r["vgpr_spill"] for r in list(q.values())+list(m.values())))

    def test_actual_launch_bound_resource_tradeoff(self):
        from pathlib import Path
        root=Path(__file__).resolve().parent/"fixtures"
        old=parse((root/"kernel_resources_mmvq_7d5e415.txt").read_text(encoding="utf-8").splitlines(),"mmvq")["kernels"]
        new=parse((root/"kernel_resources_mmvq_e074d4e.txt").read_text(encoding="utf-8").splitlines(),"mmvq")["kernels"]
        mask=[k for k in old if k.startswith("mask_")]
        self.assertEqual(len(mask),15)
        self.assertTrue(all(new[k]["lds_bytes_per_block"]<old[k]["lds_bytes_per_block"] for k in mask))
        self.assertEqual(sum(new[k]["scratch_bytes_per_lane"]==44 for k in mask),11)
        self.assertEqual(sum(new[k]["scratch_bytes_per_lane"]==0 for k in mask),4)
        self.assertEqual(new["mask_2_1_1"]["lds_bytes_per_block"],1920)

    def test_actual_direct_writer_resources(self):
        from pathlib import Path
        root=Path(__file__).resolve().parent/"fixtures"
        baseline=parse((root/"kernel_resources_mmvq_7d5e415.txt").read_text(encoding="utf-8").splitlines(),"mmvq")["kernels"]
        new=parse((root/"kernel_resources_mmvq_088b748.txt").read_text(encoding="utf-8").splitlines(),"mmvq")["kernels"]
        mask=[k for k in baseline if k.startswith("mask_")]
        self.assertEqual(len(mask),15)
        self.assertTrue(all(1024<=new[k]["lds_bytes_per_block"]<=3072 and new[k]["lds_bytes_per_block"]<baseline[k]["lds_bytes_per_block"] for k in mask))
        self.assertTrue(all(not new[k]["scratch_bytes_per_lane"] and not new[k]["sgpr_spill"] and not new[k]["vgpr_spill"] for k in mask))
        self.assertEqual(new["mask_2_1_1"]["lds_bytes_per_block"],1280)
        self.assertTrue(all(new[k]==baseline[k] for k in baseline if k not in mask))

    def test_exact_planner_actual_resources(self):
        from pathlib import Path
        root=Path(__file__).resolve().parent/"fixtures"
        lines=(root/"kernel_resources_exact_plan_2b5b1af.txt").read_text(encoding="utf-8").splitlines()
        k=parse(lines,"exact_plan")["kernels"]
        self.assertEqual(len(k),30)
        for family,orig,direct in (("qwen",[41024,41088,40960],[64,128,0]),("flash",[41040,41120,41280],[80,160,320])):
            self.assertEqual([k[f"{family}_original_{c}"]["lds_bytes_per_block"] for c in (2,4,8)],orig)
            self.assertEqual([k[f"{family}_scan_{c}"]["lds_bytes_per_block"] for c in (2,4,8)],direct)
            self.assertTrue(all(k[f"{family}_mask_{c}_{w}"]["lds_bytes_per_block"]==w*(1024 if family=="qwen" else 2048) for c in (2,4,8) for w in (1,2,3)))
        self.assertTrue(all(not r["scratch_bytes_per_lane"] and not r["sgpr_spill"] and not r["vgpr_spill"] for r in k.values()))
        with self.assertRaises(ValueError):parse(lines,"mmvq")
        with self.assertRaises(ValueError):parse(lines[:-1],"exact_plan")
