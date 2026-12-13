import unittest
from stage_mtp2 import transform, digest

class StageTest(unittest.TestCase):
    def setUp(self):
        self.raw=b'#include "ngram-mod.h"\nclass MTP { old; }\nclass Next {}\n'
        self.p={"schema":1,"source":"common/speculative.cpp","baseline_sha256":digest(self.raw),
                "class_start":"class MTP","class_end":"class Next","edits":[{"before":"old;","after":"new;"}]}
    def test_exact(self):
        self.assertEqual(transform(self.raw,self.p),b'#include "ngram-mod.h"\n#include "q4r_mtp2_gate.hpp"\nclass MTP { new; }\nclass Next {}\n')
    def test_source_drift(self):
        with self.assertRaises(ValueError): transform(self.raw+b"\n",self.p)
    def test_missing_anchor(self):
        self.p["edits"][0]["before"]="missing"
        with self.assertRaises(ValueError): transform(self.raw,self.p)
    def test_duplicate_anchor(self):
        raw=self.raw.replace(b"old;",b"old;old;")
        self.p["baseline_sha256"]=digest(raw)
        with self.assertRaises(ValueError): transform(raw,self.p)
    def test_outside_class(self):
        self.p["edits"][0]={"before":"class Next","after":"class Other"}
        with self.assertRaises(ValueError): transform(self.raw,self.p)
if __name__=="__main__": unittest.main()
