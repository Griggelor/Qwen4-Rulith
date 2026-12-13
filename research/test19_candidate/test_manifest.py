import tempfile,unittest
from pathlib import Path
from source_manifest import entries,require_inventory,encoded,sha,names
class ManifestTests(unittest.TestCase):
    def test_inventory(self):
        require_inventory({"a","b"},{"a","b"})
        for actual in ({"a"},{"a","b","c"},{"A","b"}):
            with self.assertRaises(ValueError):require_inventory(actual,{"a","b"})
    def test_byte_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"a";p.write_bytes(b"a\n")
            a=sha(encoded(entries(root,{"a"})))
            p.write_bytes(b"a\r\n")
            self.assertNotEqual(a,sha(encoded(entries(root,{"a"}))))
            with self.assertRaises(ValueError):entries(root,{"missing"})
    def test_canonical(self):
        self.assertEqual(encoded({"a":1,"b":2}),encoded({"b":2,"a":1}))
        self.assertEqual(names(b"a\0b\0"),{"a","b"})
        self.assertEqual(names(b""),set())
if __name__=="__main__":unittest.main()
