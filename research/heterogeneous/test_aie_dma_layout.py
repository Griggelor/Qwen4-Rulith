import importlib.util
import pathlib
import struct
import unittest

p=pathlib.Path(__file__).parent/"aie"/"dma_layout.py"
spec=importlib.util.spec_from_file_location("dma_layout",p)
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)

class DmaLayout(unittest.TestCase):
    def test_exact_record(self):
        a=list(range(-128,128))
        b=list(reversed(a))
        w=[0,1,0x8000,0x3c00,0x7bff,0xfbff,0x400,0x83ff]
        s=[0,0x80000000,1,0x3f800000,0x7f7fffff,0xff7fffff,0x00800000,0x007fffff]
        for mode in range(3):
            x=d.pack_record(a,b,w,s,mode)
            self.assertEqual(len(x),896)
            self.assertEqual(struct.unpack_from("<256h",x,0),tuple(a))
            self.assertEqual(struct.unpack_from("<256b",x,512),tuple(b))
            self.assertEqual(struct.unpack_from("<8H",x,768),tuple(w))
            self.assertEqual(struct.unpack_from("<8I",x,800),tuple(s))
            self.assertEqual(struct.unpack_from("<i",x,832),(mode,))
            self.assertEqual(x[784:800],bytes(16))
            self.assertEqual(x[836:],bytes(60))
    def test_reject(self):
        a=[0]*256;b=[0]*256;w=[0]*8;s=[0]*8
        for args in ((a[:-1],b,w,s,0),(a,[128]*256,w,s,0),
                     (a,b,[0x7c00]*8,s,0),(a,b,w,[0x7fc00000]*8,0),
                     (a,b,w,s,3)):
            with self.assertRaises(ValueError):d.pack_record(*args)
    def test_result_gate(self):
        expected=bytes(range(256))
        good=expected+struct.pack("<II",0,64)+bytes(56)
        self.assertTrue(d.check_output(good,expected))
        for bad in (good[:-1],expected+struct.pack("<II",1,64)+bytes(56),
                    expected+struct.pack("<II",0,63)+bytes(56),
                    bytes(256)+good[256:],good[:-1]+b"\1"):
            with self.assertRaises(ValueError):d.check_output(bad,expected)
if __name__=="__main__":unittest.main()
