import tempfile
import unittest
from pathlib import Path
import struct
from profile_probe import gguf_fixture, parse, SHARED, Q8

class ProfileProbeTests(unittest.TestCase):
    def test_header_fixture_is_bounded_and_aligned(self):
        with tempfile.TemporaryDirectory() as t:
            p=gguf_fixture(Path(t)/"test.gguf","q8",7,1)
            raw=p.read_bytes()
            self.assertEqual(struct.unpack_from("<4sIQQ",raw),(b"GGUF",3,1,9))
            self.assertLess(len(raw),4096)
            self.assertEqual((len(raw)-4)%32,0)
            self.assertIn(b"qwen4exp.expert_used_count",raw)
    def test_actual_log_contract(self):
        marker=f"Q4R_PERF_AUTO schema=1 family=1 master=-1 requested={Q8} added={Q8} effective={Q8} explicit=0 mtp=0 dflash=0"
        probe="Q4R_PERF_PROBE only=1"
        self.assertEqual(parse("prefix "+marker+"\n"+probe)["requested"],Q8)
        for bad in (marker,probe,marker+"\n"+marker+"\n"+probe,marker+" private/path\n"+probe):
            with self.assertRaises(ValueError):
                parse(bad)
if __name__=="__main__":
    unittest.main()
