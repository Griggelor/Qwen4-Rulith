import itertools,re,unittest
from pathlib import Path
from gdn_recurrent_report import parse,PREFIX_END,CHAIN_END
def complete():
    a=[f"Q4R_GDN_NATIVE_CELL T={t} H=4 Hk=2 N=2 Nq={nq} pad={pad} prefix_cases={2*(t+1)} parity=PASS"
       for t,pad,nq in itertools.product(range(1,9),(0,7),(1,2))]
    b=[f"Q4R_GDN_CHAIN_CELL H={h} Hk={hk} Nq={nq} pad={pad} cols={c} batches=6 max_pending=15 parity=PASS"
       for h,hk in ((4,2),(48,16)) for nq,pad,c in itertools.product((1,2),(0,7),(1,2))]
    return a+[PREFIX_END]+b+[CHAIN_END]
class GdnRecurrentEvidenceTests(unittest.TestCase):
    def test_exact_schedule_and_complete_grids(self):
        src=(Path(__file__).resolve().parents[1]/"research/gdn_native/probe.cu").read_text(encoding="utf-8")
        def vector(name):
            m=re.search(r"const int "+name+r"\[\]=\{([0-9,]+)\};",src)
            self.assertIsNotNone(m);return list(map(int,m.group(1).split(",")))
        widths=vector("widths");a=vector("accepted0");b=vector("accepted1")
        self.assertEqual(len(widths),6)
        self.assertIn("if(step==2)materialize(false);",src)
        self.assertIn("if(step==4)materialize(true);",src)
        high=0;pending=[0,0]
        for i,(w,x,y) in enumerate(zip(widths,a,b)):
            self.assertTrue(0<=x<=w and 0<=y<=w)
            pending=[pending[0]+x,pending[1]+y];high=max(high,*pending)
            if i in (2,4):pending=[0,0]
        r=parse(complete())
        self.assertEqual(r["max_pending_records"],high)
        self.assertEqual((r["prefix_geometries"],r["prefix_cases"],r["chain_geometries"],r["verify_batches"]),(32,352,16,96))
        self.assertEqual(r["physical_gpu"],"NOT_INDEPENDENTLY_ESTABLISHED")
        self.assertEqual(r["production_state_allocator"],"NOT_RUN")
        self.assertEqual(r["timing_gain"],"NOT_ESTABLISHED")
    def test_missing_duplicate_wrong_order_and_late_markers(self):
        rows=complete()
        for bad in ([],rows[:-1],rows[1:],rows[:32]+rows[33:],rows[:33]+rows[34:],
                    rows+[rows[0]],rows+[CHAIN_END],[rows[0]]+rows,
                    [rows[33]]+rows,rows[:33]+[PREFIX_END]+rows[33:]):
            with self.subTest(length=len(bad)),self.assertRaises(ValueError):parse(bad)
    def test_wrong_geometry_acceptance_and_partial_claims(self):
        rows=complete()
        for i,old,new in ((0,"Hk=2","Hk=16"),(0,"prefix_cases=4","prefix_cases=6"),
                          (0,"prefix_cases=4","prefix_cases=04"),(0,"parity=PASS","parity=FAIL"),
                          (33,"max_pending=15","max_pending=7"),(33,"batches=6","batches=5"),
                          (33,"H=4","H=48"),(33,"cols=1","cols=3"),
                          (33,"max_pending=15","max_pending=015"),(49,"batches=96","batches=95")):
            bad=list(rows);self.assertIn(old,bad[i]);bad[i]=bad[i].replace(old,new)
            with self.subTest(i=i,new=new),self.assertRaises(ValueError):parse(bad)
        self.assertEqual(parse(["unrelated private context"]+rows)["state"],"SYNTHETIC_RECURRENT_PARITY_REPORTED")
