import unittest
from dense_fabric_report import DENSE, RESOURCE, FABRIC, parse_dense, parse_fabric
def dense():
    return [f"Q4R_DENSE_Q8_RESOURCE C={c} arm={a} threads={128 if a==2 else 32} regs=32 lds_bytes=0 local_bytes=0 max_threads=256 occupancy_blocks=8" for c,a in sorted(RESOURCE)]+[
        f"Q4R_DENSE_Q8_CELL K={k} M={m} C={c} pad={p} arm={a} min_us=1 median_us=2 max_us=3 parity=PASS" for k,m,c,p,a in sorted(DENSE)]+["Q4R_DENSE_Q8_COMPLETE cells=96"]
def fabric(mapped_sizes=(),status="NOT_RUN",can=1):
    r=[f"Q4R_FABRIC_DEVICE arch=gfx1151 cu=40 can_map_host={can}"]
    for n,g,s,mode in sorted(FABRIC):
        r.append(f"Q4R_FABRIC_CELL allocation=device bytes={n} groups={g} stride={s} mode={mode} min_us=1 median_us=2 max_us=3 logical_gbps={n/2000:.8g} parity=PASS")
    for n,g,s,mode in sorted(FABRIC):
        if n in mapped_sizes:r.append(f"Q4R_FABRIC_CELL allocation=host_mapped bytes={n} groups={g} stride={s} mode={mode} min_us=1 median_us=2 max_us=3 logical_gbps={n/2000:.8g} parity=PASS")
    if status:r.append("Q4R_FABRIC_MAPPED "+status)
    r.append(f"Q4R_FABRIC_COMPLETE device_cells=96 mapped_cells={12*len(mapped_sizes)}")
    return r
class DenseFabricTests(unittest.TestCase):
    def test_dense_complete(self):
        r=parse_dense(dense());self.assertEqual(r["complete_cells"],96);self.assertEqual(len(r["resources"]),12)
    def test_dense_failures(self):
        a=dense()
        for bad in (a[:-1],a[1:],a[:-2]+a[-1:],a[:-1]+[a[-2],a[-1]],a+[a[0]], [a[0].replace("regs=32","regs=0")]+a[1:]):
            with self.assertRaises(ValueError):parse_dense(bad)
    def test_fabric_complete(self):
        r=parse_fabric(fabric());self.assertEqual(r["device_cells"],96);self.assertEqual(r["mapped_status"],"NOT_RUN")
        r=parse_fabric(fabric(tuple(1<<n for n in range(20,28)),None));self.assertEqual(r["mapped_cells"],96)
    def test_fabric_blocked(self):
        r=parse_fabric(fabric((1<<20,),"BLOCKED stage=allocate code=2"));self.assertEqual(r["mapped_cells"],12)
        r=parse_fabric(fabric((),"BLOCKED stage=capability",0));self.assertEqual(r["mapped_cells"],0)
    def test_ordered_update_contract(self):
        r=fabric((1<<20,),"BLOCKED stage=allocate code=2")
        r[0]=r[0].replace("DEVICE arch","DEVICE schema=2 arch")
        # Update follows all timing cells for its allocation and size.
        updates=[f"Q4R_FABRIC_UPDATE allocation=device bytes={1<<n} epochs=2 groups=160 stride=17 ordered=PASS parity=PASS" for n in range(20,28)]
        updates.append("Q4R_FABRIC_UPDATE allocation=host_mapped bytes=1048576 epochs=2 groups=160 stride=17 ordered=PASS parity=PASS")
        r=r[:-2]+updates+r[-2:]
        report=parse_fabric(r)
        self.assertEqual(report["probe_schema"],2)
        self.assertEqual(len(report["ordered_write_sizes"]),9)
        for bad in (r[:-3]+r[-2:],r[:-2]+[updates[0]]+r[-2:],
                    r[:1]+[updates[0]]+r[1:],r[:1]+[r[1].replace("allocation=device","allocation=host_mapped")]+r[2:],
                    [r[0].replace("schema=2 ","")]+r[1:]):
            with self.assertRaises(ValueError):parse_fabric(bad)
    def test_fabric_failures(self):
        a=fabric()
        for bad in (a[:-1],a[0:1]+a[2:],a[:-1]+[a[1],a[-1]],a[:1]+[a[1].replace("logical_gbps=","logical_gbps=9")]+a[2:],
                    fabric((1<<21,),"BLOCKED stage=map code=1"),fabric((1<<20,),None),fabric((),"BLOCKED stage=capability",1)):
            with self.assertRaises(ValueError):parse_fabric(bad)
if __name__=="__main__":unittest.main()
