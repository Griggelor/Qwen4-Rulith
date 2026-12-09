import unittest
from apply_trace import digest, transform


class PatchTests(unittest.TestCase):
    def spec(self, data, edits):
        return {"schema": 1, "source": "src/models/qwen4exp.cpp",
                "baseline_sha256": digest(data), "edits": edits}

    def test_exact(self):
        data = b"abc def"
        spec = self.spec(data, [{"before": "abc", "after": "abc log"}])
        self.assertEqual(transform(data, spec), b"abc log def")
        with self.assertRaises(ValueError):
            transform(b"abc log def", spec)

    def test_backend_source_and_reject_other_paths(self):
        data = b"abc"
        spec = self.spec(data, [{"before": "abc", "after": "abc log"}])
        spec["source"] = "ggml/src/ggml-cuda/fattn.cu"
        self.assertEqual(transform(data, spec), b"abc log")
        spec["source"] = "../other.cpp"
        with self.assertRaises(ValueError):
            transform(data, spec)

    def test_optimization_source_allowlist(self):
        for path in ('tools/server/server-context.cpp', 'tools/server/server.cpp', 'common/speculative.cpp', 'tools/server/CMakeLists.txt', 'ggml/src/ggml-cuda/mmq.cuh', 'ggml/src/ggml-cuda/mmvq.cu', 'ggml/src/ggml-cuda/idx-relu-sum.cu', 'ggml/src/ggml-cuda/idx-relu-sum.cuh', 'ggml/src/ggml-cuda/ggml-cuda.cu', 'src/llama-lazy-reader.h'):
            spec = self.spec(b'abc', [{'before': 'abc', 'after': 'new'}])
            spec['source'] = path
            self.assertEqual(transform(b'abc', spec), b'new')
            with self.assertRaises(ValueError):
                transform(b'changed', spec)

    def test_source_drift(self):
        spec = self.spec(b"abc", [{"before": "abc", "after": "xyz"}])
        with self.assertRaises(ValueError):
            transform(b"abcd", spec)

    def test_ambiguous_or_missing(self):
        for anchor in ("abc", "missing", ""):
            data = b"abc abc"
            with self.assertRaises(ValueError):
                transform(data, self.spec(data, [{"before": anchor, "after": "x"}]))


if __name__ == "__main__":
    unittest.main()
