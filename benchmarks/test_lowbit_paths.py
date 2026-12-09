import unittest
from run_matrix import child_env,validate_cell,KERNEL_CHECK_PHASES
from support_report import summarize,require_feature_evidence
from test_integer_paths import DD,FD,DPP,DC
from test_pair_decode import PAIR,CHECK,WAVE,WAVECHECK,DEF
from test_runtime_evidence import AUTO,MOE,DEFAULT,MTP,REQ,PLE

LD="Q4R_FLASH_LOWBIT_DEFAULT schema=1 family=0 enabled=1"
LOW="Q4R_FLASH_LOWBIT_REUSE active=1 kind=2 K=640 M=2560 tokens=2 capacity=2 experts=512 picks=10"
LC="Q4R_FLASH_LOWBIT_REUSE_CHECK pass=1 kind=2 K=640 M=2560 tokens=2 capacity=2"

class LowbitPaths(unittest.TestCase):
    def test_isolated_all_formats(self):
        for kind in (1,2,3,4):
            for k,m in ((640,2560),(2560,640)):
                for t in (2,3,4,5,8):
                    cap=2 if t==2 else 4 if t<=4 else 8
                    active=f"Q4R_FLASH_LOWBIT_REUSE active=1 kind={kind} K={k} M={m} tokens={t} capacity={cap} experts=512 picks=10"
                    check=f"Q4R_FLASH_LOWBIT_REUSE_CHECK pass=1 kind={kind} K={k} M={m} tokens={t} capacity={cap}"
                    group=[LD,DD.replace("enabled=1","enabled=0"),FD,active]
                    if kind==4 and k==640:
                        with self.assertRaises(ValueError):
                            require_feature_evidence(summarize(group),"off","flash-lowbit-reuse",2)
                        continue
                    require_feature_evidence(summarize(group),"off","flash-lowbit-reuse",2)
                    require_feature_evidence(summarize(group+[check]),"off","flash-lowbit-reuse-check",2)
                    with self.assertRaises(ValueError):
                        require_feature_evidence(summarize(group+[check]),"off","flash-lowbit-reuse",2)
        with self.assertRaises(ValueError):
            validate_cell("flash-lowbit-reuse","off","greedy")
    def test_wrong_kind_and_width(self):
        group=[LD,LOW]
        for bad in ([LOW],group+[LC.replace("kind=2","kind=1")],group+[LC.replace("tokens=2","tokens=3")],group+[LD]):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(bad),"off","flash-lowbit-reuse-check",2)
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(group),"off","flash-lowbit-reuse",1)
    def test_qwen_cumulative_default_off(self):
        group=[AUTO,MOE,DEFAULT,MTP,REQ,PLE,DEF.replace("family=0","family=1"),DD.replace("family=0","family=1"),FD.replace("family=0","family=1"),WAVE,PAIR,DPP,LD.replace("family=0 enabled=1","family=1 enabled=0")]
        require_feature_evidence(summarize(group),"fixed4","auto-profile-lowbit")
        require_feature_evidence(summarize(group+[CHECK,WAVECHECK,DC]),"fixed4","auto-profile-lowbit-check")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(group),"fixed4","auto-profile-integer")
        self.assertIn("auto-profile-lowbit-check",KERNEL_CHECK_PHASES)
        _,controls=child_env({"Q4R_FLASH_LOWBIT_REUSE":"0"},"flash-lowbit-reuse","off")
        self.assertEqual(controls["Q4R_FLASH_LOWBIT_REUSE"],"1")
        self.assertEqual(controls["Q4R_PERF_AUTO"],"0")
