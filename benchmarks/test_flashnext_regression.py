import copy
import hashlib
import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch
import flashnext_regression as f
from run_matrix import child_env
from support_report import summarize

class FlashNextRegressionTests(unittest.TestCase):
    def meta(self):
        return {"general.architecture":"qwen4exp","general.file_type":123,
                "qwen4exp.block_count":48,"qwen4exp.embedding_length":2560,
                "qwen4exp.attention.head_count":24,"qwen4exp.attention.head_count_kv":2}

    def test_exact_family_and_exl3_tensor_evidence(self):
        self.assertEqual(f.verify_family(self.meta(),[8,259,304],[259])["exl3_tensor_types"],[259,304])
        for key,val in (("general.architecture","qwen4"),("general.file_type",-1),
                        ("qwen4exp.block_count",40),("qwen4exp.embedding_length",2048),
                        ("qwen4exp.attention.head_count",16),("qwen4exp.attention.head_count_kv",1)):
            with self.subTest(key=key),self.assertRaises(ValueError):
                f.verify_family(dict(self.meta(),**{key:val}),[259],[259])
        for types in ([],[0,1],[267,280,296,312]):
            with self.assertRaises(ValueError):
                f.verify_family(self.meta(),types,types)
        for types,expert,family in (([0,12,13,14],[12,13],"gguf"),
                                    ([1,8,23,304],[23],"gguf"),
                                    ([1,8,259,304],[259],"exl3"),
                                    ([1,12,259],[12,259],"mixed")):
            self.assertEqual(f.verify_family(self.meta(),types,expert)["quant_family"],family)
            self.assertEqual(f.verify_family(self.meta(),types,expert,family)["quant_family"],family)
            with self.assertRaises(ValueError):
                f.verify_family(self.meta(),types,expert,"gguf" if family!="gguf" else "exl3")
        with self.assertRaises(ValueError):
            f.verify_family(self.meta(),[8,12],[])
        with self.assertRaises(ValueError):
            f.verify_family(self.meta(),[8,12],[259])

    def test_header_mixed_shards_quant_experts_and_tokenizer(self):
        meta=dict(self.meta(),**{"tokenizer.ggml.tokens":{"count":100,"sha256":"a"*64},
                                "tokenizer.ggml.merges":{"count":80,"sha256":"b"*64}})
        a={"metadata":meta,"tensors":[{"name":"blk.0.ffn_gate_exps.weight","type":12}]}
        b={"metadata":{},"tensors":[{"name":"blk.1.ffn_down_exps.weight","type":13}]}
        with patch.object(f,"metadata",side_effect=[a,b]):
            h=f.header_evidence(["first","second"],"gguf")
            self.assertEqual(h["expert_tensor_types"],[12,13])
            self.assertEqual(h["tokenizer.ggml.tokens"],meta["tokenizer.ggml.tokens"])
        with patch.object(f,"metadata",side_effect=[a,a]),self.assertRaises(ValueError):
            f.header_evidence(["first","second"])
        with patch.object(f,"metadata",side_effect=[a,dict(b,metadata={"qwen4exp.block_count":40})]),self.assertRaises(ValueError):
            f.header_evidence(["first","second"])

    def test_png_deterministic_valid_crc_and_dimensions(self):
        png=f.fixture_png(32)
        self.assertEqual(png,f.fixture_png(32))
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))
        pos=8; chunks={}
        while pos<len(png):
            n,kind=struct.unpack_from(">I4s",png,pos)
            data=png[pos+8:pos+8+n]
            self.assertEqual(struct.unpack_from(">I",png,pos+8+n)[0],zlib.crc32(kind+data)&0xffffffff)
            chunks[kind]=data
            pos+=12+n
        self.assertEqual(struct.unpack(">IIBBBBB",chunks[b"IHDR"]),(32,32,8,2,0,0,0))
        data=zlib.decompress(chunks[b"IDAT"])
        self.assertEqual(len(data),32*(1+32*3))
        self.assertEqual(data[1:4],bytes([232,36,47]))
        self.assertEqual(data[1+16*3:4+16*3],bytes([39,178,83]))

    def test_actual_prefix_not_character_estimate(self):
        corpus="a b c d "*2000
        text,ids=f.choose_prefix(corpus,1024,lambda s:[1]*len(s.split()))
        self.assertEqual(text,corpus[:len(text)])
        self.assertTrue(1024<=len(ids)<=1280)
        with self.assertRaises(ValueError):
            f.choose_prefix("short",1024,lambda s:[1]*len(s))

    def test_marker_and_local_model_binding(self):
        with tempfile.TemporaryDirectory() as t:
            model=Path(t)/"a.gguf";model.touch()
            marker="<__media_"+"A"*32+"__>"
            props={"total_slots":1,"modalities":{"vision":True},"model_path":str(model),"media_marker":marker}
            self.assertEqual(f.props_marker(props,model),marker)
            prompt=f.vision_prompt("prefix",marker,b"image")
            self.assertEqual(prompt["prompt_string"].count(marker),1)
            self.assertEqual(prompt["multimodal_data"],["aW1hZ2U="])
            for bad in (dict(props,total_slots=2),dict(props,modalities={"vision":False}),dict(props,media_marker="x")):
                with self.assertRaises(ValueError):
                    f.props_marker(bad,model)
            with self.assertRaises(ValueError):
                f.vision_prompt("collision"+marker,marker,b"image")

    def test_long_media_geometry_fails_closed(self):
        ev=f.media_events(["private text: unrelated","slot encoding mtmd batch from idx = 72001, n_chunks = 1"])
        self.assertEqual(ev,[(72001,1)])
        self.assertEqual(f.require_media(ev,"vision",72000,73500),72001)
        for bad in ([],[(100,1)],[(74000,1)],[(72001,2)],[(72001,1),(72002,1)]):
            with self.assertRaises(ValueError):
                f.require_media(bad,"vision",72000,73500)
        with self.assertRaises(ValueError):
            f.require_media(ev,"text",72000,73500)

    def test_cold_fixed_output_and_media_not_inferred(self):
        result={"stop":True,"truncated":False,"tokens_evaluated":73500,"tokens_predicted":2,
                "stop_type":"limit","tokens":[1,2],"timings":{"cache_n":0,"prompt_n":73500,
                "predicted_n":2,"prompt_ms":1000,"predicted_ms":40}}
        row=f.validate_case(result,"vision",72000,[(72001,1)],2,1.04)
        self.assertEqual(row["decode_tps"],25)
        self.assertEqual(row["media_encode_index"],72001)
        for bad in (dict(result,truncated=True),dict(result,tokens_predicted=1),
                    dict(result,timings=dict(result["timings"],cache_n=1)),
                    dict(result,timings=dict(result["timings"],draft_n=2,draft_n_accepted=1))):
            with self.assertRaises(ValueError):
                f.validate_case(bad,"vision",72000,[(72001,1)],2,1.04)

    def test_catalog_mode_and_shared_phase_scope(self):
        with tempfile.TemporaryDirectory() as t:
            hip=Path(t)/"hip"
            (hip/"rocblas"/"library").mkdir(parents=True)
            pack=hip.parent/".kpack";pack.mkdir();(pack/"blas_lib_gfx1151.kpack").touch()
            env,controls=f.catalog_env({"rocblas_tensile_libpath":"bad","Q4R_Q8_REUSE_NARROW":"1"},"ple-io-pool",hip,"local")
            self.assertEqual(env["ROCBLAS_TENSILE_LIBPATH"],str(hip/"rocblas"/"library"))
            self.assertNotIn("rocblas_tensile_libpath",env)
            self.assertNotIn("Q4R_Q8_REUSE_NARROW",env)
            self.assertEqual(controls["Q4R_PLE_IO_POOL"],"1")
            hostile,_=f.catalog_env({},"baseline",hip,"hostile-pathfix")
            self.assertFalse(Path(hostile["ROCBLAS_TENSILE_LIBPATH"]).exists())
            (pack/"blas_lib_gfx1151.kpack").unlink()
            with self.assertRaises(ValueError):
                f.catalog_env({},"baseline",hip,"local")
        self.assertNotIn("q8-expert-narrow",f.SHARED_PHASES)
        self.assertNotIn("dual-combined",f.SHARED_PHASES)

    def report(self):
        _,controls=child_env({},"baseline","off")
        report={k:"id" for k in f.COMPARE_KEYS}
        report.update(schema=2,state="CLIENT_PASS_REVIEW_LOGS",phase="baseline",catalog_mode="local",
                      kernel_parity_diagnostic=False,engine_id="engine",controls=controls,support=summarize([]),
                      timing_scope="traced_raw_completion_diagnostic",log_verbosity=4,
                      contexts=[72000],batch=8192,ubatch=8192,repeats=1,output_tokens=2,seed=42,context_window=262144)
        report["model_header"]=f.verify_family(self.meta(),[12,14],[12])
        report["model_header"].update({"tokenizer.ggml.tokens":{"count":100,"sha256":"a"*64},
                                       "tokenizer.ggml.merges":{"count":80,"sha256":"b"*64}})
        report["model_shards"]=[{"bytes":100000,"sha256":"a"*64}]
        report["rows"]=[dict(context=72000,kind=k,repeat=0,prefix_tokens=72000,
                             prompt_tokens=73500 if k=="vision" else 72030,
                             media_encode_index=72001 if k=="vision" else None,output_tokens=2,
                             prefill_tps=1000,decode_tps=50,request_seconds=75,
                             timings=dict(predicted_n=2,predicted_ms=40.),
                             prefix_sha256="a"*64,prefix_token_hash="b"*64,text_prompt_token_hash="c"*64,
                             output_token_hash="d"*64) for k in ("text","vision")]
        return report

    def test_runtime_identity_scope(self):
        a=self.report();b=copy.deepcopy(a)
        a["runtime_identity"]=dict(schema=1,state="LOCAL_RUNTIME_MATCHES_MANIFEST",test_id="Test16",files=300,bytes=1000000,manifest_sha256="a"*64,runtime_sha256="a"*64)
        with self.assertRaises(ValueError):f.compare(a,b,allow_engine_change=True)
        b["runtime_identity"]=dict(a["runtime_identity"],runtime_sha256="b"*64)
        with self.assertRaises(ValueError):f.compare(a,b)
        self.assertEqual(f.compare(a,b,allow_engine_change=True)["runtime_identity_a"],a["runtime_identity"])

    def test_quantization_tradeoff_separate_from_engine_parity(self):
        a=self.report();b=copy.deepcopy(a)
        b["model_id"]="another quant"
        b["model_header"].update(quant_family="exl3",expert_tensor_types=[259])
        b["model_shards"]=[{"bytes":90000,"sha256":"b"*64}]
        b["rows"][0]["output_token_hash"]="f"*64
        result=f.compare(a,b,quantization_comparison=True)
        self.assertEqual(result["state"],"QUANTIZATION_TRADEOFF_REVIEW_REQUIRED")
        self.assertFalse(result["rows"][0]["output_hashes_equal_observation"])
        self.assertNotIn("all_greedy_hashes_match",result)
        self.assertEqual(result["model_bytes_b"],90000)
        with self.assertRaises(ValueError):
            f.compare(a,b)
        with self.assertRaises(ValueError):
            f.compare(a,a,quantization_comparison=True)
        for key,val in (("engine_id","other"),("phase","ple-io-pool"),("projector_id","other")):
            with self.assertRaises(ValueError):
                f.compare(a,dict(b,**{key:val}),quantization_comparison=True)
        b["model_header"]["tokenizer.ggml.merges"]={"count":80,"sha256":"c"*64}
        with self.assertRaises(ValueError):
            f.compare(a,b,quantization_comparison=True)

    def test_comparison_rejects_drift_and_reports_divergence(self):
        a=self.report();b=copy.deepcopy(a)
        b["rows"][1]["decode_tps"]=55
        b["rows"][1]["timings"]["predicted_ms"]=40/1.1
        result=f.compare(a,b)
        self.assertAlmostEqual(result["rows"][1]["decode_change_pct"],10)
        self.assertEqual(result["rows"][1]["decode_median_a"],25)
        self.assertTrue(result["all_greedy_hashes_match"])
        b["rows"][1]["output_token_hash"]="e"*64
        self.assertFalse(f.compare(a,b)["all_greedy_hashes_match"])
        for key,val in (("model_id","other"),("projector_id","other"),("engine_id","other"),
                        ("state","INCOMPLETE"),("catalog_mode","hostile-pathfix"),("kernel_parity_diagnostic",True),
                        ("timing_scope","production"),("log_verbosity",3)):
            bad=dict(a,**{key:val})
            with self.assertRaises(ValueError):
                f.compare(a,bad)
        for key,val in (("media_encode_index",1),("prefix_sha256","e"*64),("decode_tps",float("nan"))):
            bad=copy.deepcopy(a);bad["rows"][1][key]=val
            with self.assertRaises(ValueError):
                f.compare(a,bad)
        bad=copy.deepcopy(a);bad["rows"].pop()
        with self.assertRaises(ValueError):
            f.compare(a,bad)

if __name__=="__main__":
    unittest.main()
