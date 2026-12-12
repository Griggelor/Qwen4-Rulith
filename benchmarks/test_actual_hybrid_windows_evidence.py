"""Actual downloaded synthetic linked API evidence; no new model/GPU run."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
PARSER=ROOT/"research/suffix_flat/linked_report.py"
PINS={
    "off":(206,"61fd95c24dd638b3cf95118b7286a9d1621921a20153099954a2c0239712ba82"),
    "on":(306,"395f349bc30bf6421156201f8350bbf9f8455ee01156345317e3976df423e441"),
}

class ActualTest18HybridWindowsEvidence(unittest.TestCase):
    def test_exact_downloaded_off_on_api_logs(self):
        raw=PARSER.read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest(),
                         "82cfa7b11ec1cf109755f573cfa5874f814d80a0")
        spec=importlib.util.spec_from_file_location("q4r_exact_hybrid_linked_report",PARSER)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        for mode,(size,digest) in PINS.items():
            path=ROOT/"benchmarks/fixtures"/f"test18_hybrid_windows_{mode}_d3eddc8.txt"
            fixture=path.read_bytes().replace(b"\r\n",b"\n")
            self.assertEqual(len(fixture),size)
            self.assertEqual(hashlib.sha256(fixture).hexdigest(),digest)
            module.check(path,mode)
            with self.assertRaises(ValueError):module.check(path,"on" if mode=="off" else "off")
