import unittest
from expert_mmvq_report import parse,logical,geometry,EXPECTED,DEVICE,END,PREFIX,COMPACT,FUSED,FUSED_EXPECTED,NATIVE,NATIVE_FUSED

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

    def test_fused_shared_and_clamp_contract(self):
        rows=[DEVICE.replace(PREFIX,FUSED)+" cu=40 clamp=7"]
        for k,m,t,ch,s,r,a,glu,shared in sorted(FUSED_EXPECTED):
            cap=geometry(t);g=t*8 if s==0 else 8 if s==1 else 8*t//cap+1
            rect=(t*8+shared)*m//4
            rows.append(f"{FUSED}CELL K={k} M={m} tokens={t} channels={ch} capacity={cap} style={s} replay={r} arm={a} groups={g} glu={glu} shared={shared} grid={min(rect,160) if a==2 else rect} epochs=4 parity=PASS median_ms=0.1 min_ms=0.09 max_ms=0.12")
        rows.append(END.replace(PREFIX,FUSED))
        report=parse(rows,fused=True)
        self.assertEqual((report["schema"],report["complete_cells"],report["mode"]),(3,504,"fused"))
        self.assertEqual(len(report["groups"]),168)
        x=next(g for g in report["groups"] if g["tokens"]==8 and g["style"]==1 and g["shared_expert"] and g["epilogue"]=="swiglu_clamp")
        self.assertEqual(x["logical_active_tasks"],1152)
        self.assertEqual(x["logical_fused_weight_payload_bytes"],2*9*1114112)
        self.assertEqual(x["arms"][0]["launched_workgroups"],8320)
        self.assertEqual(x["synthetic_clamp_limit"],7)
        for bad in ([rows[0].replace("clamp=7","clamp=8")]+rows[1:],
                    rows[:1]+[rows[1].replace("channels=1","channels=8")]+rows[2:],
                    rows[:1]+[rows[1].replace("glu=1","glu=2")]+rows[2:],
                    rows[:1]+[rows[1].replace("shared=0","shared=1")]+rows[2:],
                    rows[:1]+[rows[1].replace("grid=2048","grid=2176")]+rows[2:],
                    rows[:-1]+[END,rows[-1]]):
            with self.assertRaises(ValueError):parse(bad,fused=True)
        with self.assertRaises(ValueError):parse(rows,compact=True)
        with self.assertRaises(ValueError):parse(rows,compact=True,fused=True)

    def test_native_reference_grids_and_mode_isolation(self):
        for fused in (False,True):
            prefix=NATIVE_FUSED if fused else NATIVE
            rows=[DEVICE.replace(PREFIX,prefix)+" cu=40"+(" clamp=7" if fused else "")+" r4=1"]
            keys=sorted(FUSED_EXPECTED if fused else {(*k,0,0) for k in EXPECTED})
            for k,m,t,ch,s,r,a,glu,shared in keys:
                cap=geometry(t);g=t*8 if s==0 else 8 if s==1 else 8*t//cap+1
                rect=(t*8+shared)*m//4
                grid=m//(2 if fused else 4)*(8+shared) if a==0 else rect if a==1 else min(rect,160)
                tail=f" glu={glu} shared={shared}" if fused else ""
                rows.append(f"{prefix}CELL K={k} M={m} tokens={t} channels={ch} capacity={cap} style={s} replay={r} arm={a} groups={g}{tail} grid={grid} epochs=4 parity=PASS median_ms=0.1 min_ms=0.09 max_ms=0.12")
            rows.append(END.replace(PREFIX,prefix))
            kwargs={"native_fused":True} if fused else {"native":True}
            report=parse(rows,**kwargs)
            self.assertEqual((report["schema"],report["complete_cells"]),(5 if fused else 4,504))
            self.assertTrue(all(g["upstream_reference_rows_per_block"]==(2 if fused else 4) and g["upstream_reference_launches"]==1 for g in report["groups"]))
            self.assertTrue(all(g["arms"][0]["arm"]=="upstream_nonreuse" and g["arms"][1]["arm"]=="original_reuse_rectangular" for g in report["groups"]))
            first=keys[0];k,m,t,ch,s,r,a,glu,shared=first
            old=m//(2 if fused else 4)*(8+shared)
            rect=(t*8+shared)*m//4
            if old==rect:rect+=1
            for bad in ([rows[0].replace("r4=1","r4=3")]+rows[1:],
                        rows[:1]+[rows[1].replace(f"grid={old} ",f"grid={rect} ")]+rows[2:],
                        rows[:-1]+[END,rows[-1]]):
                with self.assertRaises(ValueError):parse(bad,**kwargs)
            with self.assertRaises(ValueError):parse(rows,compact=True)
            with self.assertRaises(ValueError):parse(rows,**({"native":True} if fused else {"native_fused":True}))
