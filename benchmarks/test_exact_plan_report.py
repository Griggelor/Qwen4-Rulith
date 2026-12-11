import unittest
from exact_plan_report import parse,EXPECTED,DEVICE,END
def fixture():
    rows=[DEVICE]
    for e,p,t,c,f,s,r,a in sorted(EXPECTED):
        rows.append(f"Q4R_EXACT_PLAN_CELL experts={e} picks={p} tokens={t} capacity={c} fixed={f} style={s} replay={r} arm={a} threads={c*(8 if p==8 else 16)} epochs=4 parity=PASS median_ms=0.1 min_ms=0.09 max_ms=0.12")
    return rows+[END]
class ExactPlanReportTests(unittest.TestCase):
    def test_complete_and_fixed_override(self):
        r=parse(fixture())
        self.assertEqual((r["complete_cells"],len(r["groups"])),(408,136))
        fixed=[g for g in r["groups"] if g["fixed_capacity_8"]]
        self.assertEqual(len(fixed),24)
        self.assertTrue(all(g["original_scan"]=="global" and g["threads"]==64 and g["capacity"]==8 for g in fixed))
        self.assertEqual(len([g for g in r["groups"] if g["picks"]==10 and g["mask_words"]==3]),16)
    def test_reject_incomplete_and_malformed(self):
        a=fixture()
        for bad in (a[1:],a[:-1],a[:2]+a[1:],a+[a[-2]],
                    a[:1]+[a[1].replace("threads=16","threads=32")]+a[2:],
                    a[:1]+[a[1].replace("fixed=0","fixed=1")]+a[2:],
                    a[:1]+[a[1].replace("epochs=4","epochs=3")]+a[2:],
                    a[:1]+[a[1].replace("max_ms=0.12","max_ms=0.08")]+a[2:]):
            with self.assertRaises(ValueError):parse(bad)
