import unittest
from build_pinned import REQUIRED, select_objects


class HostCompileTests(unittest.TestCase):
    def test_exact_native_objects(self):
        listing = "unrelated.obj: CXX_COMPILER\n"
        listing += "\n".join(t.replace("/", "\\") + ": CXX_COMPILER__Release" for t in REQUIRED)
        self.assertEqual(select_objects(listing), list(REQUIRED))

    def test_reject_missing_duplicate_or_similar(self):
        for listing in (
            REQUIRED[0] + ": CXX\n",
            "\n".join(t + ": CXX" for t in (*REQUIRED, REQUIRED[1])),
            "\n".join("other/" + t + ": CXX" for t in REQUIRED),
        ):
            with self.assertRaises(RuntimeError):
                select_objects(listing)


if __name__ == "__main__":
    unittest.main()
