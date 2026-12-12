import random
import struct
import tempfile
import unittest
from pathlib import Path
from q8_tile_probe import (BLOCK_BYTES, RAW, PALETTE4, HIGH3, analyze, decode_tile,
                           encode_tile, packed_tile, tile_ids, sample_plan,
                           tile_cost_bounds, bounded_feasibility)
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


def gguf(raw, kind=8, offset=0, dims=None, name="blk.0.ffn_gate_exps.weight", split=None, minimal=False, empty=False):
    vals={"general.architecture":"qwen4exp","general.file_type":7,
          "qwen4exp.block_count":40,"qwen4exp.embedding_length":2048,
          "qwen4exp.attention.head_count":16,"qwen4exp.attention.head_count_kv":2,
          "general.alignment":32}
    if minimal:
        vals={}
    if split is not None:
        vals.update(dict(zip(("split.no","split.count","split.tensors.count"),split)))
    meta=b"".join(string(k)+(struct.pack("<I",8)+string(v) if isinstance(v,str)
                              else struct.pack("<II",4,v)) for k,v in vals.items())
    dims=dims or [32,len(raw)//BLOCK_BYTES]
    table=string(name)+struct.pack("<I",len(dims))
    table+=struct.pack("<"+"Q"*len(dims),*dims)+struct.pack("<IQ",kind,offset)
    head=b"GGUF"+struct.pack("<IQQ",3,0 if empty else 1,len(vals))+meta+(b"" if empty else table)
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

    def test_weighted_estimate_and_partial_tail(self):
        with tempfile.TemporaryDirectory() as d:
            # One large incompressible tensor and one small compressible
            # tensor. Equal per-tensor sample counts exaggerate savings.
            p,q=Path(d)/"first.gguf",Path(d)/"second.gguf"
            tile=raw_tile("random",128)
            big=tile*20+raw_tile("random",7)
            small=raw_tile("palette",128)
            p.write_bytes(gguf(big,name="blk.0.ffn_gate_exps.weight",split=(0,2,2)))
            q.write_bytes(gguf(small,name="blk.1.ffn_gate_exps.weight",split=(1,2,2),minimal=True))
            r=analyze([q,p],128,1)
            g=r["aggregate"]
            expected=20*(len(encode_tile(tile))+8)+(len(encode_tile(big[-7*34:]))+8)+8+len(encode_tile(small))+16
            self.assertEqual(r["declared_shard_coverage"],"DECLARED_SPLIT_SET_COMPLETE")
            self.assertEqual(g["sampled_tiles"],3)
            self.assertEqual(g["total_tiles"],22)
            self.assertEqual(g["exact_tail_tiles"],1)
            self.assertEqual(g["tensor_weighted_estimated_packed_bytes"],expected)
            self.assertGreater(g["sampled_net_saving"],g["tensor_weighted_estimated_net_saving"])
            self.assertFalse(g["all_q8_tiles_sampled"])
            self.assertIsNone(g["exact_packed_bytes_if_exhaustive"])
            self.assertFalse(g["candidate_above_10pct_dual_feasibility_gate"])
            full=analyze([p,q],128,32)["aggregate"]
            self.assertEqual(full["exact_packed_bytes_if_exhaustive"],expected)
            self.assertTrue(full["all_q8_tiles_sampled"])
            self.assertEqual(sample_plan(7,128,1),(0,7,[]))
    def test_format_bounds_all_sizes_and_exact_codec(self):
        for n in range(1,1025):
            lo,hi=tile_cost_bounds(n)
            self.assertLessEqual(lo,hi)
            self.assertEqual(hi,((1+34*n+15)&~15)+8)
            self.assertEqual(lo,min(((1+34*n+15)&~15),((18+20*n+15)&~15),((10+32*n+15)&~15))+8)
        for n in (1,7,128,1024):
            for mode in ("random","palette","high"):
                raw=raw_tile(mode,n)
                cost=len(encode_tile(raw))+8
                lo,hi=tile_cost_bounds(n)
                self.assertLessEqual(lo,cost)
                self.assertLessEqual(cost,hi)
        for n in (False,0,1025,1.5):
            with self.assertRaises(ValueError):tile_cost_bounds(n)

    def test_conservative_interval_against_biased_samples(self):
        # The single evenly placed sample is deliberately compressible;
        # every other full tile is incompressible. The point estimate passes
        # while the deterministic bound correctly cannot qualify the gate.
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fixture.gguf"
            high=raw_tile("palette",128);low=raw_tile("random",128)
            p.write_bytes(gguf(low*5+high+low*4+raw_tile("random",7)))
            partial=analyze([p],128,1)["aggregate"]
            exact=analyze([p],128,32)["aggregate"]
            self.assertTrue(partial["candidate_above_10pct_dual_feasibility_gate"])
            bounds=partial["deterministic_codec_bounds"]
            self.assertEqual(bounds["ten_percent_codec_state"],"UNRESOLVED_FROM_SAMPLES")
            self.assertEqual(partial["unsampled_full_tiles"],9)
            cost=exact["exact_packed_bytes_if_exhaustive"]
            self.assertLessEqual(bounds["min_possible_packed_bytes"],cost)
            self.assertLessEqual(cost,bounds["max_possible_packed_bytes"])
            self.assertEqual(exact["deterministic_codec_bounds"]["min_possible_packed_bytes"],cost)
            self.assertEqual(exact["deterministic_codec_bounds"]["max_possible_packed_bytes"],cost)
            self.assertEqual(exact["deterministic_codec_bounds"]["ten_percent_codec_state"],
                             "IMPOSSIBLE_CODEC_SAVING_AT_LEAST_10PCT")

    def test_exact_threshold_and_guaranteed_partial_case(self):
        self.assertEqual(bounded_feasibility(90,0,0,100)["ten_percent_codec_state"],
                         "GUARANTEED_CODEC_SAVING_AT_LEAST_10PCT")
        self.assertEqual(bounded_feasibility(91,0,0,100)["ten_percent_codec_state"],
                         "IMPOSSIBLE_CODEC_SAVING_AT_LEAST_10PCT")
        self.assertEqual(bounded_feasibility(80,10,11,100)["ten_percent_codec_state"],
                         "UNRESOLVED_FROM_SAMPLES")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fixture.gguf"
            p.write_bytes(gguf(raw_tile("palette",128)*10))
            r=analyze([p],128,9)["aggregate"]
            self.assertFalse(r["all_q8_tiles_sampled"])
            self.assertEqual(r["deterministic_codec_bounds"]["ten_percent_codec_state"],
                             "GUARANTEED_CODEC_SAVING_AT_LEAST_10PCT")

    def test_split_rejections(self):
        with tempfile.TemporaryDirectory() as d:
            p,q=Path(d)/"first.gguf",Path(d)/"second.gguf"
            raw=raw_tile("palette",2)
            p.write_bytes(gguf(raw,split=(0,2,2)))
            with self.assertRaises(ValueError):analyze([p],128,1)
            for split in (None,(0,2,2),(1,3,2),(1,2,3),(1,2,2)):
                # Last variant duplicates the first tensor name.
                q.write_bytes(gguf(raw,split=split))
                with self.assertRaises(ValueError):analyze([p,q],128,1)
            p.write_bytes(gguf(raw))
            q.write_bytes(gguf(raw,name="other"))
            with self.assertRaises(ValueError):analyze([p,q],128,1)
    def test_pinned_split_writer_forms(self):
        with tempfile.TemporaryDirectory() as d:
            p,q=Path(d)/"first.gguf",Path(d)/"second.gguf"
            raw=raw_tile("palette",2)
            p.write_bytes(gguf(b"",split=(0,2,1),empty=True))
            q.write_bytes(gguf(raw,split=(1,2,1),minimal=True))
            self.assertEqual(analyze([p,q])["declared_shard_coverage"],"DECLARED_SPLIT_SET_COMPLETE")
            p.write_bytes(gguf(raw,split=(0,0,1)))
            self.assertEqual(analyze([p])["declared_shard_coverage"],"MERGED_UNSPLIT_HEADER")
            p.write_bytes(gguf(b"",empty=True))
            with self.assertRaises(ValueError):metadata(p,tensor_directory=True)
            p.write_bytes(gguf(raw,split=(0,2,2)))
            q.write_bytes(gguf(raw,name="other",split=(1,2,2)).replace(b"qwen4exp",b"qwen9exp"))
            with self.assertRaises(ValueError):analyze([p,q])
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
