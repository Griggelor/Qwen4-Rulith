import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from check_patch_evidence import check, SPECS


class EvidenceTests(unittest.TestCase):
    def test_exact_bytes_and_drift(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            reports = root / "reports"
            reports.mkdir()
            policy = {"patches":{}}
            for report, name in SPECS.items():
                raw = b'{\r\n}\r\n'
                (root / name).write_bytes(raw)
                required = {"spec_sha256":hashlib.sha256(raw).hexdigest(),
                            "after_sha256":"a"*64}
                policy["patches"][report] = required
                (reports / report).write_text(json.dumps(required))
            check(policy, root)
            check(policy, root, reports)
            (reports / "patch.json").write_text("{}")
            with self.assertRaises(ValueError):
                check(policy, root, reports)
            (root / "graph_trace.json").write_bytes(b'{\n}\n')
            with self.assertRaises(ValueError):
                check(policy, root)


if __name__ == "__main__":
    unittest.main()
