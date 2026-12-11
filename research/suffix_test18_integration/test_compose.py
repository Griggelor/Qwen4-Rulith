import unittest
from stage_test18 import compose,SIMPLE,NEXT,OLD_INCLUDE,NEW_INCLUDE

BASE=OLD_INCLUDE+b"\nbase header\n"+SIMPLE+b" original\n"+NEXT+b" end\n"
HYBRID=NEW_INCLUDE+b"\nbase header\n"+SIMPLE+b" candidate\n"+NEXT+b" end\n"
POST=BASE.replace(b"base header",b"Test18 header").replace(b" end\n",b" Test18 end\n")
FINAL=HYBRID.replace(b"base header",b"Test18 header").replace(b" end\n",b" Test18 end\n")
class ComposeTests(unittest.TestCase):
    def test_exact_disjoint_composition(self):
        self.assertEqual(compose(BASE,HYBRID,POST),FINAL)
    def test_conflicting_or_unexpected_mutation_rejected(self):
        for bad in (POST.replace(b" original",b" Test18 modified"),
                    POST.replace(OLD_INCLUDE,b"no include"),
                    POST+OLD_INCLUDE,
                    POST+SIMPLE):
            with self.subTest(bad=bad),self.assertRaises(ValueError):compose(BASE,HYBRID,bad)
        with self.assertRaises(ValueError):compose(BASE,HYBRID+b"unexpected",POST)
        with self.assertRaises(ValueError):compose(BASE,BASE,POST)
if __name__=="__main__":unittest.main()
