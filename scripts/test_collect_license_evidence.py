import tempfile
import unittest
from pathlib import Path

from collect_license_evidence import EXTRA, collect, sha


class LicenseEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.tree = self.root / "tree"
        self.site = self.root / "site"
        self.site.mkdir()
        for rel in EXTRA:
            p = self.tree / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("fixture license", encoding="utf-8")
        self.notice = self.site / "LICENSE"
        self.notice.write_text("fixture SDK notice", encoding="utf-8")
        self.inv = {"schema": 1, "source_lock": {}, "project_commit": "fixture",
                    "sdk_packages": [], "sdk_license_candidates": {"LICENSE": {"sha256": sha(self.notice)}}}

    def test_text_evidence_not_clearance(self):
        result = collect(self.tree, self.site, self.inv)
        self.assertEqual(result["state"], "EVIDENCE_ONLY_NOT_LICENSE_CLEARANCE")
        self.assertEqual(set(result["upstream_additional_notices"]), set(EXTRA))
        self.assertEqual(result["sdk_notice_candidates"]["LICENSE"]["text"], "fixture SDK notice")

    def test_changed_notice_fails(self):
        self.notice.write_text("changed", encoding="utf-8")
        with self.assertRaises(ValueError):
            collect(self.tree, self.site, self.inv)

    def test_missing_upstream_fails(self):
        (self.tree / EXTRA[0]).unlink()
        with self.assertRaises(FileNotFoundError):
            collect(self.tree, self.site, self.inv)

    def test_non_utf8_not_silently_discarded(self):
        self.notice.write_bytes(b"\xff")
        self.inv["sdk_license_candidates"]["LICENSE"]["sha256"] = sha(self.notice)
        self.assertEqual(collect(self.tree, self.site, self.inv)["sdk_notice_candidates"]["LICENSE"]["state"], "NON_UTF8")

    def test_path_escape_rejected(self):
        self.inv["sdk_license_candidates"]["../outside"] = {"sha256": "x"}
        with self.assertRaises(ValueError):
            collect(self.tree, self.site, self.inv)


if __name__ == "__main__":
    unittest.main()
