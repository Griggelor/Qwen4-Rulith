import unittest
from expert_mmvq_report import parse,logical,geometry,EXPECTED,DEVICE,END,PREFIX,COMPACT

def fixture():
    rows=[DEVICE]
    for k,m,t,ch,s,r,a in sorted(EXPECTED):
        g=t*8 if s==0 else 8 if s==1 else 8*t//geometry(t)+1
        rows.append(f"Q4R_EXPERT_MMVQ_CELL K={k} M={m} tokens={t} channels={ch} capacity={geometry(t)} style={s} replay={r} arm={a} groups={g} epochs=4 parity=PASS median_ms=0.1 min_ms=0.09 max_ms=0.12")
    return rows+[END]

class ExpertMMVQReportTests(unittest.TestCase):
    def test_complete(self):
        r=parse(fixture());self.assertEqual(r["complete_cells"],504)
        self.assertEqual(len(r["groups"]),168)
        self.assertTrue(all(g["arms"][0]["reference_over_arm_median_ratio"]==1 for g in r["groups"]))
        x=next(g for g in r["groups"] if g["tokens"]==8 and g["style"]==1)
        self.assertEqual(x["logical_routing"]["groups"],8)
        self.assertEqual(x["logical_routing"]["logical_weight_reuse_fraction"],.875)
    def test_logical(self):
        r=logical(2048,512,8,8)
        self.assertEqual(r["rectangular_workgroups"],8192)
        self.assertEqual(r["nonempty_job_workgroups"],1024)
        self.assertEqual(r["empty_job_workgroups"],7168)
        self.assertEqual(r["grouped_weight_payload_bytes"],8912896)
        with self.assertRaises(ValueError):logical(2048,512,8,1)
    def test_reject(self):
        rows=fixture()
        for bad in (rows[1:],rows[:-1],rows[:2]+rows[1:],rows+[rows[-2]],
                    rows[:1]+[rows[1].replace("capacity=2","capacity=4")]+rows[2:],
                    rows[:1]+[rows[1].replace("groups=16","groups=15")]+rows[2:],
                    rows[:1]+[rows[1].replace("min_ms=0.09","min_ms=0.2")]+rows[2:],
                    rows[:1]+[rows[1].replace("epochs=4","epochs=3")]+rows[2:]):
            with self.assertRaises(ValueError):parse(bad)

    def test_compact_mode_and_grid_isolation(self):
        rows=[DEVICE.replace(PREFIX,COMPACT)+" cu=40"]
        for line,key in zip(fixture()[1:-1],sorted(EXPECTED)):
            k,m,t,ch,s,r,a=key;rect=m//4*t*8
            rows.append(line.replace(PREFIX,COMPACT).replace(" epochs=4",f" grid={min(rect,160) if a==2 else rect} epochs=4"))
        rows.append(END.replace(PREFIX,COMPACT))
        r=parse(rows,True)
        self.assertEqual((r["complete_cells"],r["reported_cu"],r["mode"]),(504,40,"compact"))
        self.assertTrue(all(g["arms"][2]["launched_workgroups"]==160 for g in r["groups"]))
        self.assertTrue(all(g["narrow_rectangular_over_compact_median_ratio"]==1 for g in r["groups"]))
        for bad in ([rows[0].replace("cu=40","cu=0")]+rows[1:],
                    [rows[0].replace("cu=40","cu=41")]+rows[1:],
                    rows[:-1]+[END,rows[-1]],
                    rows[:1]+[rows[1].replace("grid=8192","grid=0")]+rows[2:]):
            with self.assertRaises(ValueError):parse(bad,True)
        with self.assertRaises(ValueError):parse(rows)
        with self.assertRaises(ValueError):parse(fixture(),True)
