import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from run_matrix import child_env, command, gguf_shards, identity


class MatrixTests(unittest.TestCase):
    def test_isolated_controls(self):
        env, c = child_env({"Path": "keep", "STRIX_SKIP_OPS": "MUL", "llama_arg_model": "bad",
                            "LLAMA_MTP_INDEX_SHARE": "1", "GGML_CUDA_DISABLE_GRAPHS": "1"},
                           "gather", "fixed2")
        self.assertEqual(env["Path"], "keep")
        self.assertNotIn("STRIX_SKIP_OPS", env)
        self.assertNotIn("llama_arg_model", env)
        self.assertNotIn("LLAMA_MTP_INDEX_SHARE", env)
        self.assertNotIn("GGML_CUDA_DISABLE_GRAPHS", env)
        self.assertEqual(c["STRIX_SPEC_DRAFT_BY_SLOTS"], "2")
        self.assertEqual(c["LLAMA_QSA_DECODE_GATHER"], "1")

    def test_off_and_profile(self):
        _, c = child_env({}, "indexshare", "off", True)
        self.assertFalse(any(k.startswith("LLAMA_MTP_") for k in c))
        self.assertNotIn("STRIX_SPEC_DRAFT_BY_SLOTS", c)
        self.assertEqual(c["STRIX_GPU_TIMELINE"], "16")

    def test_dedicated_command(self):
        args = SimpleNamespace(server="llama-server.exe", model="model.gguf",
                               head="head.gguf", port=19081, batch=2048, ubatch=512)
        off, on = command(args, "off"), command(args, "fixed2")
        self.assertEqual(off[off.index("--host") + 1], "127.0.0.1")
        self.assertEqual(off[off.index("--parallel") + 1], "1")
        self.assertNotIn("--spec-draft-model", off)
        self.assertEqual(on[on.index("--spec-type") + 1], "draft-mtp")
        self.assertEqual(on[on.index("--spec-draft-n-max") + 1], "2")
        self.assertEqual(on[on.index("--spec-draft-n-min") + 1], "0")

    def test_shards_and_content_identity(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "Q8-00001-of-00002.gguf"
            q = Path(t) / "Q8-00002-of-00002.gguf"
            p.write_bytes(b"one")
            with self.assertRaises(ValueError):
                gguf_shards(p)
            q.write_bytes(b"two")
            self.assertEqual(gguf_shards(p), [p.resolve(), q.resolve()])
            with self.assertRaises(ValueError):
                gguf_shards(q)
            original = identity([p,q])[0]
            self.assertNotEqual(original, identity([q,p])[0])
            q.write_bytes(b"changed")
            self.assertNotEqual(original, identity([p,q])[0])


if __name__ == "__main__":
    unittest.main()
