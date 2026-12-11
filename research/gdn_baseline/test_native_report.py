"""Synthetic evidence parser tests, not device execution."""
import unittest
from native_report import parse, PREFIX, GEOMETRIES, COMPLETE

def fixture():
    lines=[PREFIX+"DEVICE arch=gfx1151:sramecc-:xnack- warp=32 runtime=70000000 driver=70000000 rounds=8 iterations=64"]
    for h,t,n in sorted(GEOMETRIES):
        for replay in (0,1):
            for arm in (0,1):
                stages=1 if arm else 3 if t*n==1 else 6
                times="0.002 min_ms=0.001 max_ms=0.003" if arm else "0.01 min_ms=0.009 max_ms=0.012"
                lines.append(PREFIX+f"CELL H={h} T={t} N={n} arm={arm} replay={replay} stages={stages} median_ms="+times)
        lines.append(PREFIX+f"PARITY H={h} T={t} N={n} direct=1 epochs=4 guards=PASS written=PASS finite_bits=PASS nan_class=PASS")
    return "\n".join(lines+[COMPLETE])+"\n"

class NativeReportTest(unittest.TestCase):
    def test_complete(self):
        report=parse(fixture().replace("\n","\r\n").encode())
        self.assertEqual(report["timing_cells"],192)
        self.assertEqual(report["parity_geometries"],48)
        self.assertEqual(len(report["pairs"]),96)
        self.assertTrue(all(x["reference_over_candidate_median"]==5 for x in report["pairs"]))
        self.assertTrue(all(x["observed_interval_relation"]=="candidate_faster" for x in report["pairs"]))
        self.assertEqual(report["model_speedup"],"NOT_ESTABLISHED")
    def test_invalid(self):
        full=fixture()
        lines=full.splitlines()
        variants=["\n".join(lines[1:]),"\n".join(lines[:-1]),"\n".join([lines[0],lines[0]]+lines[1:]),
            "\n".join(lines[:2]+lines[1:]),"\n".join(lines[:1]+lines[2:]),
            full.replace("gfx1151","gfx1100",1),full.replace("warp=32","warp=64",1),
            full.replace("stages=3","stages=4",1),full.replace("H=32","H=31",1),
            full.replace("median_ms=0.01","median_ms=nan",1),
            full.replace("max_ms=0.012","max_ms=0.0001",1),
            full.replace("min_ms=0.009","min_ms=0",1),
            full.replace("written=PASS","written=FAIL",1),
            full.replace("epochs=4","epochs=3",1),
            full+PREFIX+"UNKNOWN\n",full+COMPLETE+"\n"]
        for v in variants:
            with self.subTest(case=v[:100]),self.assertRaises(ValueError):
                parse(v.encode())
if __name__=="__main__":
    unittest.main()
