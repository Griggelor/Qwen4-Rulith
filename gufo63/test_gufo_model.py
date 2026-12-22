import tempfile
import unittest
from pathlib import Path

import gufo_model as g


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.weights = self.root / "UD-Q4_K_XL"
        self.weights.mkdir()
        for path in (self.weights / g.MODEL, self.weights / g.SECOND,
                     self.root / g.MTP, self.root / g.MMPROJ):
            path.write_bytes(b"GGUF")

    def test_resolve_directory_and_command(self):
        parts = g.resolve(str(self.root))
        self.assertEqual(parts.model, self.weights / g.MODEL)
        self.assertEqual(parts.mtp, self.root / g.MTP)
        self.assertEqual(parts.mmproj, self.root / g.MMPROJ)
        argv = g.command("C:/Program Files/Gufo/gufo.exe", parts, 9010, "nano", 262144)
        self.assertEqual(argv, ["C:/Program Files/Gufo/gufo.exe", "serve", "--host", "127.0.0.1", "--port", "9010", "llm", "--model", str(parts.model), "--served-model-name", "nano", "--sessions", "1", "--context", "262144", "--speculative", "mtp", "--mtp-model", str(parts.mtp), "--mmproj", str(parts.mmproj)])

    def test_missing_split_and_wrong_model(self):
        (self.weights / g.SECOND).unlink()
        with self.assertRaisesRegex(ValueError, "Second"):
            g.resolve(str(self.weights / g.MODEL))
        with self.assertRaisesRegex(ValueError, "first"):
            g.resolve(str(self.root / g.MTP))

    def test_missing_sidecar_and_explicit_override(self):
        (self.root / g.MTP).unlink()
        with self.assertRaisesRegex(ValueError, "Missing MTP"):
            g.resolve(str(self.weights / g.MODEL))
        custom = self.root / "custom.gguf"
        custom.write_bytes(b"GGUF")
        self.assertEqual(g.resolve(str(self.weights), mtp_model=str(custom)).mtp, custom)
        with self.assertRaisesRegex(ValueError, "existing GGUF"):
            g.resolve(str(self.weights), mtp_model=str(custom), mmproj=str(self.root / "missing.gguf"))

    def test_ambiguous_sidecar_needs_override(self):
        sibling = self.root / "vision"
        sibling.mkdir()
        (sibling / g.MMPROJ).write_bytes(b"GGUF")
        with self.assertRaisesRegex(ValueError, "Ambiguous vision"):
            g.resolve(str(self.weights))
        self.assertEqual(g.resolve(str(self.weights), mmproj=str(self.root / g.MMPROJ)).mmproj, self.root / g.MMPROJ)

    def test_isolation_and_header(self):
        other = self.root / "unrelated-model"
        other.mkdir()
        (self.root / g.MMPROJ).rename(other / g.MMPROJ)
        with self.assertRaisesRegex(ValueError, "Missing vision"):
            g.resolve(str(self.weights))
        (self.root / g.MMPROJ).write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "header"):
            g.resolve(str(self.weights))

    def test_invalid_command_inputs(self):
        parts = g.resolve(str(self.weights))
        for port, alias, context in [(0, "nano", 1), (65536, "nano", 1), (True, "nano", 1), (1, "", 1), (1, "nano", 0), (1, "nano", True)]:
            with self.subTest(port=port, alias=alias, context=context), self.assertRaises(ValueError):
                g.command("gufo.exe", parts, port, alias, context)


if __name__ == "__main__":
    unittest.main()
