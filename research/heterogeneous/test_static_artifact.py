import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

p=Path(__file__).parent/"aie"/"export_instructions.py"
spec=importlib.util.spec_from_file_location("static_evidence",p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class StaticEvidenceTests(unittest.TestCase):
    def test_exact_hashes_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            design=b"xclbin2\x00"+bytes(64)
            inst=b"\x01\x00\x00\x00"*17
            (root/"q4r_q8_exact.xclbin").write_bytes(design)
            (root/"instructions.bin").write_bytes(inst)
            m.export(root)
            r=json.loads((root/"design-evidence.json").read_text())
            self.assertEqual(r["instruction_words"],17)
            self.assertEqual(r["instruction_abi"],"static_le_uint32")
            self.assertEqual(r["sha256"]["instructions.bin"],hashlib.sha256(inst).hexdigest())
            self.assertEqual(r["sha256"]["q4r_q8_exact.xclbin"],hashlib.sha256(design).hexdigest())
            with self.assertRaises(FileExistsError):m.export(root)
    def test_reject_missing_and_malformed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaises(ValueError):m.export(root)
            (root/"q4r_q8_exact.xclbin").write_bytes(b"xclbin2\x00"+bytes(64))
            for bad in (b"",b"123",b"12345"):
                (root/"instructions.bin").write_bytes(bad)
                with self.assertRaises(ValueError):m.export(root)
            (root/"instructions.bin").write_bytes(bytes(4))
            (root/"q4r_q8_exact.xclbin").write_bytes(b"bad")
            with self.assertRaises(ValueError):m.export(root)

if __name__=="__main__":unittest.main()
