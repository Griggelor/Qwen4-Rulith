import hashlib,tempfile,unittest,zipfile,stat
from pathlib import Path
from reexport_test18 import NAME,verified_copy

class ExactTest18ReexportTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.source=self.root/"outer.zip"
        self.out=self.root/NAME
        self.payload=b"fixture exact bytes"
    def prepare(self,entries=None):
        with zipfile.ZipFile(self.source,"w") as z:
            for name,data in (entries if entries is not None else [(NAME,self.payload)]):z.writestr(name,data)
        raw=self.source.read_bytes()
        return dict(outer_size=len(raw),outer_sha=hashlib.sha256(raw).hexdigest(),
                    inner_size=len(self.payload),inner_sha=hashlib.sha256(self.payload).hexdigest())
    def test_exact_bytes_and_no_overwrite(self):
        kw=self.prepare();verified_copy(self.source,self.out,**kw)
        self.assertEqual(self.out.read_bytes(),self.payload)
        with self.assertRaises(FileExistsError):verified_copy(self.source,self.out,**kw)
        self.assertEqual(self.out.read_bytes(),self.payload)
    def test_outer_and_inner_identity_fail_closed(self):
        kw=self.prepare()
        for changed in (dict(outer_sha="0"*64),dict(outer_size=kw["outer_size"]-1),dict(inner_sha="0"*64),dict(inner_size=1)):
            with self.assertRaises(ValueError):verified_copy(self.source,self.out,**dict(kw,**changed))
            self.assertFalse(self.out.exists())
    def test_unexpected_members_and_symlink(self):
        symlink=zipfile.ZipInfo(NAME);symlink.create_system=3;symlink.external_attr=(stat.S_IFLNK|0o777)<<16
        for entries in ([(NAME,self.payload),("extra",b"x")],[("../"+NAME,self.payload)],[(symlink,self.payload)]):
            kw=self.prepare(entries)
            with self.assertRaises(ValueError):verified_copy(self.source,self.out,**kw)
            self.assertFalse(self.out.exists())
