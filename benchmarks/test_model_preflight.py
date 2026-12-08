import struct
import tempfile
import unittest
from pathlib import Path
from model_preflight import check, metadata, preflight


def fixture(**updates):
    values = {"general.architecture":"qwen4exp", "general.file_type":7,
              "qwen4exp.block_count":41, "qwen4exp.nextn_predict_layers":1,
              "qwen4exp.embedding_length":2048, "qwen4exp.attention.head_count":16,
              "qwen4exp.attention.head_count_kv":2}
    values.update(updates)
    return values


def string(s):
    data = s.encode()
    return struct.pack("<Q",len(data)) + data


def gguf(values):
    rows = []
    for key,v in values.items():
        rows.append(string(key) + (struct.pack("<I",8)+string(v) if isinstance(v,str)
                                   else struct.pack("<II",4,v)))
    # Ignore a tokenizer string array, without retaining its contents.
    rows.append(string("tokenizer.ggml.tokens")+struct.pack("<IIQ",9,8,2)+string("a")+string("b"))
    return b"GGUF"+struct.pack("<IQQ",3,1,len(rows))+b"".join(rows)


class ModelPreflightTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.model = Path(t.name)/"model.gguf"
        self.head = Path(t.name)/"mtp.gguf"

    def test_header_pair(self):
        self.model.write_bytes(gguf(fixture()))
        self.head.write_bytes(gguf(fixture()))
        r = preflight(self.model,self.head)
        self.assertEqual(r["state"],"HEADER_MATCH_ONLY")
        self.assertEqual(r["head"]["nextn_layers"],1)
        self.assertNotIn("tokenizer.ggml.tokens",metadata(self.head))

    def test_wrong_family_or_quant(self):
        for updates in ({"general.architecture":"qwen4_moe"},
                        {"general.file_type":2},
                        {"qwen4exp.embedding_length":2560},
                        {"qwen4exp.block_count":49}):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                check(fixture(**updates))

    def test_head_required_and_distinct(self):
        self.model.write_bytes(gguf(fixture()))
        self.head.write_bytes(gguf(fixture(**{"qwen4exp.block_count":40,"qwen4exp.nextn_predict_layers":0})))
        with self.assertRaises(ValueError):
            preflight(self.model,self.head)
        with self.assertRaises(ValueError):
            preflight(self.model,self.model)

    def test_truncated_array(self):
        self.model.write_bytes(gguf(fixture())[:-1])
        with self.assertRaises(ValueError):
            metadata(self.model)


if __name__ == "__main__":
    unittest.main()
