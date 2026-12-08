import tempfile
import unittest
from pathlib import Path
from runtime_sources import OPENMP, SUBDIR, resolve_openmp, staging_state


class RuntimeSourceTests(unittest.TestCase):
    def make_dll(self, root, version, *, arch="x64", debug=True):
        base = root / "Microsoft Visual Studio/2022/Enterprise/VC/Redist/MSVC" / version
        if debug:
            base /= "debug_nonredist"
        p = base / arch / SUBDIR / OPENMP
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"fixture")
        return p

    def test_prefer_regular_candidate(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = self.make_dll(root, "14.44.1", debug=False)
            self.make_dll(root, "14.50.1")
            self.assertEqual(resolve_openmp(lambda *_: p, [root]),
                             (p, "VS redistributable candidate", False))

    def test_debug_candidate_is_audit_only_and_numeric_version_wins(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.make_dll(root, "14.9.9")
            p = self.make_dll(root, "14.10.1")
            self.make_dll(root, "15.0.0", arch="arm64")
            got, origin, audit = resolve_openmp(lambda *_: None, [root])
            self.assertEqual(got, p)
            self.assertIn("debug_nonredist", origin)
            self.assertTrue(audit)

    def test_misclassified_debug_path_is_not_redist(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = self.make_dll(root, "14.44.1")
            self.assertTrue(resolve_openmp(lambda *_: p, [root])[2])

    def test_missing_and_wrong_arch_are_not_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.make_dll(root, "14.44.1", arch="x86")
            self.assertEqual(resolve_openmp(lambda *_: root / OPENMP, [root]),
                             (None, "OpenMP runtime not found", False))

    def test_state_distinguishes_audit_and_incomplete(self):
        self.assertEqual(staging_state([], True), "STAGED_AUDIT_ONLY")
        self.assertEqual(staging_state([], False), "STAGED_NOT_RELEASED")
        self.assertEqual(staging_state(["missing"], True), "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
