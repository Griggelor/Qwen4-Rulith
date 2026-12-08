import struct
import tempfile
import unittest
from pathlib import Path
from model_preflight import check, metadata, preflight, check_dflash, DFLASH_SHA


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

    def test_reviewed_dflash_metadata(self):
        vocab = {"count":248320,"sha256":"a"*64}
        merges = {"count":123,"sha256":"b"*64}
        target = {"tokenizer.ggml.tokens":vocab,"tokenizer.ggml.merges":merges}
        drafter = dict(target, **{"general.architecture":"dflash","general.file_type":15,
            "dflash.block_count":5,"dflash.embedding_length":2048,"dflash.attention.head_count":16,
            "dflash.attention.head_count_kv":2,"dflash.block_size":8,"dflash.selector_rank":256,
            "dflash.selector_top_k":16,"dflash.target_layers":[20,24,28,32,36],
            "dflash.target_feature":"hc_mixed","dflash.attention.causal":True,"tokenizer.ggml.mask_token_id":248077})
        self.assertEqual(check_dflash(drafter,target)["expected_sha256"],DFLASH_SHA[15])
        for key,val in (("dflash.target_feature","stream_mean"),("dflash.target_layers",[19,23,27,31,35]),
                        ("dflash.attention.causal",False),("dflash.selector_rank",128),
                        ("tokenizer.ggml.tokens",{"count":248320,"sha256":"c"*64})):
            with self.subTest(key=key),self.assertRaises(ValueError):
                check_dflash(dict(drafter, **{key:val}),target)

    def test_selected_array_and_vocabulary_digest(self):
        rows = [string("dflash.target_layers")+struct.pack("<IIQ5I",9,4,5,20,24,28,32,36),
                string("tokenizer.ggml.tokens")+struct.pack("<IIQ",9,8,2)+string("a")+string("b")]
        self.model.write_bytes(b"GGUF"+struct.pack("<IQQ",3,1,len(rows))+b"".join(rows))
        m = metadata(self.model, tokenizer_hashes=True)
        self.assertEqual(m["dflash.target_layers"],[20,24,28,32,36])
        self.assertEqual(m["tokenizer.ggml.tokens"]["count"],2)
        self.assertEqual(len(m["tokenizer.ggml.tokens"]["sha256"]),64)
        self.assertNotIn("tokenizer.ggml.tokens",metadata(self.model))

    def test_truncated_array(self):
        self.model.write_bytes(gguf(fixture())[:-1])
        with self.assertRaises(ValueError):
            metadata(self.model)


if __name__ == "__main__":
    unittest.main()
