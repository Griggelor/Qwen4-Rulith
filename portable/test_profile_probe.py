import tempfile
import unittest
from pathlib import Path
import struct
from profile_probe import gguf_fixture, parse, parse_moe, parse_runtime, parse_normalized, parse_pair, parse_integer, SHARED, Q8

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
    def test_moe_marker_is_exact_and_unique(self):
        marker="Q4R_MOE_DEFAULTS schema=1 family=2 compact=1 scan=1"
        self.assertEqual(parse_moe("prefix "+marker),{"family":2,"compact":1,"scan":1})
        for bad in ("",marker+"\n"+marker,marker+" path",marker.replace("scan=1","scan=2"),
                    marker.replace("family=2","family=3")):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                parse_moe(bad)
    def test_runtime_and_cli_marker_contract(self):
        marker="Q4R_RUNTIME_DEFAULTS schema=1 family=1 skip_clone=1 tail_init=1 log=1"
        normalized="Q4R_SPEC_NORMALIZED schema=1 old=2 new=1 kind=1"
        self.assertEqual(parse_runtime(marker),{"family":1,"skip_clone":1,"tail_init":1,"log":1})
        self.assertEqual(parse_normalized(normalized),1)
        self.assertEqual(parse_normalized(marker),0)
        for bad in ("",marker+"\n"+marker,marker+" path",marker.replace("log=1","log=3")):
            with self.assertRaises(ValueError):
                parse_runtime(bad)
        for bad in (normalized+"\n"+normalized,normalized+" path",normalized.replace("kind=1","kind=0")):
            with self.assertRaises(ValueError):
                parse_normalized(bad)
    def test_pair_marker_unique_exact(self):
        marker="Q4R_QSA_PAIR_DEFAULT schema=1 family=1 enabled=1"
        self.assertEqual(parse_pair("prefix "+marker),{"family":1,"enabled":1})
        for bad in ("",marker+"\n"+marker,marker+" path",marker.replace("enabled=1","enabled=2")):
            with self.assertRaises(ValueError):
                parse_pair(bad)
    def test_integer_markers_unique_exact(self):
        for name in ("Q4R_FLASH_Q8_DEFAULT","Q4R_QSA_DPP_DEFAULT","Q4R_FLASH_LOWBIT_DEFAULT"):
            marker=name+" schema=1 family=2 enabled=1"
            self.assertEqual(parse_integer("prefix "+marker,name),{"family":2,"enabled":1})
            for bad in ("",marker+"\n"+marker,marker+" path",marker.replace("enabled=1","enabled=2")):
                with self.assertRaises(ValueError):
                    parse_integer(bad,name)
        with self.assertRaises(ValueError):
            parse_integer("private","arbitrary")
    def test_lowbit_default_rejects_non_numeric_family(self):
        with self.assertRaises(ValueError):
            parse_integer("Q4R_FLASH_LOWBIT_DEFAULT schema=1 family=3 enabled=1","Q4R_FLASH_LOWBIT_DEFAULT")
if __name__=="__main__":
    unittest.main()
