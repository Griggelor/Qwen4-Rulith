import random
import struct
import tempfile
import unittest
from pathlib import Path
from q8_tile_probe import (BLOCK_BYTES, RAW, PALETTE4, HIGH3, analyze, decode_tile,
                           encode_tile, packed_tile, tile_ids)
from model_preflight import metadata


def raw_tile(mode, n=128):
    r=random.Random(44)
    out=bytearray()
    for i in range(n):
        out.extend(struct.pack("<H",r.randrange(65536)))
        if mode=="palette":
            out.extend(r.randrange(8) if r.random()<.97 else r.randrange(256) for _ in range(32))
        elif mode=="high":
            out.extend(r.randrange(112) if r.random()<.98 else r.randrange(256) for _ in range(32))
        else:
            out.extend(r.randrange(256) for _ in range(32))
    return bytes(out)


def string(s):
    data=s.encode()
    return struct.pack("<Q",len(data))+data


def gguf(raw, kind=8, offset=0, dims=None):
    vals={"general.architecture":"qwen4exp","general.file_type":7,
          "qwen4exp.block_count":40,"qwen4exp.embedding_length":2048,
          "qwen4exp.attention.head_count":16,"qwen4exp.attention.head_count_kv":2,
          "general.alignment":32}
    meta=b"".join(string(k)+(struct.pack("<I",8)+string(v) if isinstance(v,str)
                              else struct.pack("<II",4,v)) for k,v in vals.items())
    dims=dims or [32,len(raw)//BLOCK_BYTES]
    table=string("blk.0.ffn_gate_exps.weight")+struct.pack("<I",len(dims))
    table+=struct.pack("<"+"Q"*len(dims),*dims)+struct.pack("<IQ",kind,offset)
    head=b"GGUF"+struct.pack("<IQQ",3,1,len(vals))+meta+table
    return head+bytes((-len(head))%32)+raw


class CodecTests(unittest.TestCase):
    def test_roundtrip_modes_and_partial_tiles(self):
        for size in (1,7,128,1024):
            for mode in ("random","palette","high"):
                raw=raw_tile(mode,size)
                for codec in (PALETTE4,HIGH3):
                    self.assertEqual(decode_tile(packed_tile(raw,codec),size),raw)
                enc=encode_tile(raw)
                self.assertEqual(decode_tile(enc,size),raw)
                self.assertEqual(len(enc)%16,0)
        self.assertEqual(encode_tile(raw_tile("random"))[0],RAW)
        self.assertEqual(encode_tile(raw_tile("palette"))[0],PALETTE4)
        self.assertEqual(encode_tile(raw_tile("high"))[0],HIGH3)

    def test_invalid_codec(self):
        raw=raw_tile("palette")
        data=packed_tile(raw,PALETTE4)
        for bad in (b"",data[:-16],bytes([99])+data[1:]):
            with self.assertRaises(ValueError):
                decode_tile(bad,128)
        duplicate=bytearray(data)
        duplicate[2]=duplicate[1]
        with self.assertRaises(ValueError):
            decode_tile(bytes(duplicate),128)

    def test_sampling(self):
        self.assertEqual(list(tile_ids(8,3)),[0,3,7])
        self.assertEqual(list(tile_ids(8,1)),[4])
        self.assertEqual(list(tile_ids(2,8)),[0,1])

    def test_gguf_and_net_overhead(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fixture.gguf"
            raw=raw_tile("palette",256)
            p.write_bytes(gguf(raw))
            self.assertNotIn("general.alignment",metadata(p))
            m=metadata(p,tensor_directory=True)
            self.assertEqual(m["tensors"][0]["q8_bytes"],len(raw))
            r=analyze([p],128,2)
            self.assertEqual(r["state"],"OFFLINE_CODEC_FEASIBILITY_ONLY")
            g=r["aggregate"]
            self.assertEqual(g["sampled_bytes"],len(raw))
            expected=sum(len(encode_tile(raw[i:i+128*34]))+8 for i in (0,128*34))+8
            self.assertEqual(g["packed_bytes"],expected)
            self.assertTrue(g["candidate_above_10pct_sample_gate"])
            self.assertNotIn(str(p),str(r))
            self.assertNotIn("blk.0.ffn",str(r))
            self.assertEqual(len(r["model_sha256"][0]),64)

    def test_bad_directory(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fixture.gguf"
            raw=raw_tile("random",4)
            for bad in (gguf(raw)[:-1],gguf(raw,offset=1),gguf(raw,dims=[31,4])):
                p.write_bytes(bad)
                with self.assertRaises(ValueError):
                    metadata(p,tensor_directory=True)


if __name__=="__main__":
    unittest.main()
