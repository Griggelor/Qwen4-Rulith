import unittest
from run_matrix import child_env, validate_cell, PHASES
from support_report import summarize, require_feature_evidence, COMPACT_TILE_WIDTHS

Q8 = "Q4R_Q8_COMPACT_MOE J=32 tokens=8192 K=2048 M=512 experts=256 picks=8 rect_blocks=65536 compact_blocks=2048"
FLASH = "Q4R_FLASH_COMPACT_MOE type=8 J=32 tokens=8192 K=2560 M=640 experts=512 picks=10 rect_blocks=65536 compact_blocks=2048"

class CompactTileTests(unittest.TestCase):
    def test_isolated_controls(self):
        parent={"fork_compact_j":"48","FORK_COMPACT_J":"64","PATH":"keep"}
        env,_=child_env(parent,"baseline","off")
        self.assertNotIn("FORK_COMPACT_J",env)
        self.assertNotIn("fork_compact_j",env)
        for prefix,flag in (("q8","Q4R_Q8_COMPACT_MOE"),("flash","Q4R_FLASH_COMPACT_MOE")):
            for j in COMPACT_TILE_WIDTHS:
                p=f"{prefix}-compact-j{j}"
                env,controls=child_env(parent,p,"off")
                self.assertEqual(controls[flag],"1")
                self.assertEqual(env["FORK_COMPACT_J"],str(j))
                self.assertNotIn("fork_compact_j",env)
                self.assertEqual(env["PATH"],"keep")
    def test_actual_width(self):
        for prefix,line,family in (("q8",Q8,1),("flash",FLASH,2)):
            for j in COMPACT_TILE_WIDTHS:
                p=f"{prefix}-compact-j{j}"
                match=line.replace("J=32",f"J={j}")
                require_feature_evidence(summarize([match]),"off",p,family)
                with self.assertRaises(ValueError):
                    require_feature_evidence(summarize([]),"off",p,family)
                with self.assertRaises(ValueError):
                    require_feature_evidence(summarize([match]),"off",p,3-family)
                other=16 if j!=16 else 32
                with self.assertRaises(ValueError):
                    require_feature_evidence(summarize([match,line.replace("J=32",f"J={other}")]),"off",p,family)
    def test_drafter_not_allowed(self):
        with self.assertRaises(ValueError):
            validate_cell("q8-compact-j32","fixed4","greedy")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([Q8]),"fixed4","q8-compact-j32",1)

if __name__=="__main__":
    unittest.main()
