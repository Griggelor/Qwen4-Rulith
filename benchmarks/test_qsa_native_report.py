import unittest
from qsa_native_report import parse,GEOMETRIES,LEGACY,RANK,DEVICE,END

def fixture(rank):
    prefix=RANK+"_CELL" if rank else LEGACY
    rows=[DEVICE] if rank else []
    for b,q in sorted(GEOMETRIES):
        if rank:
            rows.extend(f"{RANK}_FALLBACK blocks={b} queries={q} case={c} direct=PASS replay=PASS" for c in (1,2))
        for s in range(4):
            for r in range(2):
                for a in range(3 if rank else 2):
                    rows.append(f"{prefix} synthetic=1 pass=1 mutation_epochs=4 blocks={b} queries={q} style={s} replay={r} arm={a} median_ms=0.01 min_ms=0.009 max_ms=0.012")
    return rows+[END[rank]]

class NativeQSAReportTest(unittest.TestCase):
    def test_complete_versions(self):
        for rank,cells,fb in ((False,384,0),(True,576,48)):
            r=parse(fixture(rank),rank)
            self.assertEqual((r["complete_cells"],r["fallback_correctness_cases"],len(r["groups"])),(cells,fb,192))
            self.assertTrue(all(g["arms"][0]["reference_over_arm_median_ratio"]==1 for g in r["groups"]))
    def test_reject_incomplete_or_mixed(self):
        for rank in (False,True):
            rows=fixture(rank)
            for bad in (rows[:-1],rows[1:],rows[:-1]+[rows[-2],rows[-1]],
                        rows+[rows[-2]],rows[:-1]+[END[not rank],rows[-1]],
                        rows[:-2]+[rows[-2].replace("min_ms=0.009","min_ms=0.02"),rows[-1]]):
                with self.subTest(rank=rank),self.assertRaises(ValueError):parse(bad,rank)
    def test_rank_fallback_and_device(self):
        rows=fixture(True)
        for bad in (rows[:1]+rows[2:],rows[:1]+[rows[1]]+rows[1:],
                    [rows[0].replace("warp=32","warp=64")]+rows[1:],
                    rows[:1]+[rows[1].replace("replay=PASS","replay=FAIL")]+rows[2:]):
            with self.assertRaises(ValueError):parse(bad,True)
