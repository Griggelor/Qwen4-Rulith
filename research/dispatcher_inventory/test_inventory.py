import unittest
from inventory import contact,records
class DiffTests(unittest.TestCase):
    def test_roundtrip(self):
        for a,b in ((["a\n","b\n"],["a\n","x\n","b\n"]),(["a\n","b\n"],["b\n"]),
                    (["a\n","b\n"],["x\n","b\n"]),(["a\n","b\n"],["a\n","b\n"])):
            result=records(a,b)
            self.assertEqual(len(result),int(a!=b))
    def test_conservative_contact(self):
        def span(a,b):return dict(start=a,end=b)
        for a,b,c,d,expected in ((1,1,1,1,True),(1,1,1,2,True),(2,2,1,2,True),
                                  (1,2,2,3,False),(1,3,2,4,True),(1,1,2,2,False)):
            self.assertEqual(contact(span(a,b),span(c,d)),expected)
            self.assertEqual(contact(span(c,d),span(a,b)),expected)
if __name__=="__main__":unittest.main()
