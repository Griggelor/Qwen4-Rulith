import hashlib,io,stat,unittest,zipfile
from audit import check_files,strict_json
M=b'{"synthetic":1}'
P=b"test payload"
FILES={"hip/test.dll":{"sha256":hashlib.sha256(P).hexdigest(),"bytes":len(P),"origin":"fixture"}}
class AuditTests(unittest.TestCase):
    def check(self,rows,files=FILES):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            for n,v in rows:z.writestr(n,v)
        with zipfile.ZipFile(b) as z:return check_files(z,files,M)
    def test_exact_files_and_embedded_manifest(self):
        rows=[("hip/test.dll",P),("portable-manifest.json",M)]
        self.assertEqual(self.check(rows),len(P))
        for bad in ([("hip/test.dll",b"x"*len(P)),rows[1]], [rows[0],("portable-manifest.json",b"x"*len(M))],
                    rows[:-1],rows+[("hip/TEST.dll",P)],rows+[("extra",P)]):
            with self.assertRaises(ValueError):self.check(bad)
    def test_unsafe_member(self):
        symlink=zipfile.ZipInfo("hip/test.dll");symlink.create_system=3;symlink.external_attr=(stat.S_IFLNK|0o777)<<16
        for n in (symlink,"../hip/test.dll","/hip/test.dll","hip\\test.dll"):
            with self.assertRaises(ValueError):self.check([(n,P),("portable-manifest.json",M)])
    def test_json_duplicate_and_nonfinite(self):
        for raw in (b'{"a":1,"a":2}',b'{"a":NaN}'):
            with self.assertRaises(ValueError):strict_json(raw)
        self.assertEqual(strict_json(M),{"synthetic":1})
