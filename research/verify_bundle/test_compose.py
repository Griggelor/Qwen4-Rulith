import unittest
from compose import compose,render,ANCHORS,OWNERS
class Merge(unittest.TestCase):
    def setUp(self):
        self.order=list(ANCHORS)
        self.base="begin\n"+"".join(ANCHORS[n]+"\nunique "+n+"\n" for n in self.order)
        self.maps=[{k:"\n"+name+" "+k[0]+" "+k[1]+"\n" for k in OWNERS[name]} for name in ("R1","R2")]
        self.cands=[render(self.base,ANCHORS,self.order,[m]) for m in self.maps]
    def test_merge(self):
        self.assertEqual(compose(self.base,*self.cands),render(self.base,ANCHORS,self.order,self.maps))
    def test_missing(self):
        with self.assertRaises(ValueError):compose(self.base,self.base,self.cands[1])
    def test_mutation(self):
        with self.assertRaises(ValueError):compose(self.base,self.cands[0].replace("unique hc","modified hc"),self.cands[1])
    def test_duplicate(self):
        with self.assertRaises(ValueError):compose(self.base,self.cands[0]+ANCHORS["include"],self.cands[1])
    def test_unowned(self):
        m=dict(self.maps[0]);m[("gdn","after")]="unreviewed"
        with self.assertRaises(ValueError):compose(self.base,render(self.base,ANCHORS,self.order,[m]),self.cands[1])
if __name__=="__main__":unittest.main()
