import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from run_matrix import child_env, command, gguf_shards, identity, RULITH_HIP_GATES, RULITH_QSA_GATES, validate_cell, bind_private_sidecar


class MatrixTests(unittest.TestCase):
    def test_automatic_profile_controls_and_ablation(self):
        for mode in ("off","fixed4","adaptive","dflashadaptive","dualadaptive"):
            env,controls=child_env({"q4r_perf_auto":"1","Q4R_Q8_REUSE_NARROW":"1"},"baseline",mode)
            self.assertEqual(controls["Q4R_PERF_AUTO"],"0")
            self.assertNotIn("q4r_perf_auto",env)
            self.assertNotIn("Q4R_Q8_REUSE_NARROW",env)
            env,auto=child_env({},"auto-profile",mode)
            self.assertEqual(auto["Q4R_PERF_AUTO"],"1")
            self.assertNotIn("Q4R_MTP_NO_HISTORY_COPY",auto)
            self.assertEqual(auto["STRIX_SPEC_ADAPT"],controls["STRIX_SPEC_ADAPT"])
            validate_cell("auto-profile",mode,"greedy")
            _,check=child_env({},"auto-profile-check",mode)
            self.assertEqual(check,dict(auto,Q4R_Q8_EXPERT_REUSE_CHECK="1",
                                        Q4R_QSA_DIRECT_PREFILL_CHECK="1",Q4R_QSA_WAVE32_DECODE_CHECK="1",
                                        Q4R_MOE_DESCRIPTOR_SCAN_CHECK="1",GGML_CUDA_DISABLE_GRAPHS="1"))
            validate_cell("auto-profile-check",mode,"greedy")
            _,moe=child_env({"Q4R_MOE_DESCRIPTOR_SCAN":"0","Q4R_FLASH_COMPACT_MOE":"0"},"auto-profile-moe",mode)
            self.assertEqual(moe,auto)
            self.assertNotIn("Q4R_MOE_DESCRIPTOR_SCAN",moe)
            self.assertNotIn("Q4R_FLASH_COMPACT_MOE",moe)
            self.assertEqual(child_env({},"auto-profile-moe-check",mode)[1],check)
            validate_cell("auto-profile-moe",mode,"greedy")
            validate_cell("auto-profile-moe-check",mode,"greedy")
            if mode=="fixed4":
                self.assertNotIn("LLAMA_MTP_QSA",auto)
                self.assertNotIn("LLAMA_MTP_INDEX_SHARE",auto)
                self.assertEqual(auto["STRIX_SPEC_DRAFT_CAP"],"4")

    def test_test12_controls(self):
        for phase in ("auto-profile-runtime","auto-profile-runtime-check","sampler-clone-skip","q8-compact-tail","q8-compact-tail-check"):
            env,controls=child_env({"Q4R_RUNTIME_LOG":"0","Q4R_MOE_TAIL_INIT":"0"},phase,"fixed4")
            self.assertEqual(env["Q4R_RUNTIME_LOG"],"1")
            validate_cell(phase,"fixed4","greedy")
            if phase.startswith("auto-profile-runtime"):
                self.assertEqual(controls["Q4R_PERF_AUTO"],"1")
                self.assertNotIn("Q4R_SKIP_SAMPLER_CLONE",controls)
            else:
                self.assertEqual(controls["Q4R_PERF_AUTO"],"0")
        for mode in ("off","dualadaptive"):
            with self.assertRaises(ValueError):
                validate_cell("sampler-clone-skip",mode,"greedy")
        with self.assertRaises(ValueError):
            validate_cell("auto-profile-runtime","dualadaptive","greedy")
        with self.assertRaises(ValueError):
            validate_cell("q8-compact-tail-check","fixed4","sampled")

    def test_new_compact_scan_isolation(self):
        for phase in ("q8-compact-scan","q8-compact-scan-check"):
            _,controls=child_env({"Q4R_FLASH_COMPACT_MOE":"1"} ,phase,"off")
            self.assertEqual(controls["Q4R_PERF_AUTO"],"0")
            self.assertEqual(controls["Q4R_Q8_COMPACT_MOE"],"1")
            self.assertEqual(controls["Q4R_MOE_DESCRIPTOR_SCAN"],"1")
            self.assertNotIn("Q4R_FLASH_COMPACT_MOE",controls)
            validate_cell(phase,"off","greedy")
        for phase in ("flash-compact-moe","flash-compact-scan","flash-compact-scan-check"):
            with self.assertRaises(ValueError):
                validate_cell(phase,"off","greedy")
            _,controls=child_env({},phase,"off")
            self.assertEqual(controls["Q4R_FLASH_COMPACT_MOE"],"1")
            self.assertNotIn("Q4R_Q8_COMPACT_MOE",controls)

    def test_isolated_controls(self):
        env, c = child_env({"Path": "keep", "STRIX_SKIP_OPS": "MUL", "llama_arg_model": "bad",
                            "LLAMA_MTP_INDEX_SHARE": "1", "GGML_CUDA_DISABLE_GRAPHS": "1"},
                           "no-indexshare", "fixed2")
        self.assertEqual(env["Path"], "keep")
        self.assertNotIn("STRIX_SKIP_OPS", env)
        self.assertNotIn("llama_arg_model", env)
        self.assertEqual(env["LLAMA_MTP_INDEX_SHARE"], "0")
        self.assertNotIn("GGML_CUDA_DISABLE_GRAPHS", env)
        self.assertEqual(c["STRIX_SPEC_DRAFT_BY_SLOTS"], "2")
        self.assertEqual(c["LLAMA_QSA_DECODE_GATHER"], "1")

    def test_off_and_profile(self):
        _, c = child_env({}, "baseline", "off", True)
        self.assertFalse(any(k.startswith("LLAMA_MTP_") for k in c))
        self.assertNotIn("STRIX_SPEC_DRAFT_BY_SLOTS", c)
        self.assertEqual(c["STRIX_GPU_TIMELINE"], "16")

    def test_full_baseline_and_ablation(self):
        env, baseline = child_env({"LLAMA_MMB_HC16": "1", "GGML_CUDA_ENABLE_UNIFIED_MEMORY": "0"},
                                  "baseline", "fixed1")
        self.assertEqual(len(RULITH_HIP_GATES), 24)
        self.assertEqual(len(RULITH_QSA_GATES), 14)
        for k, v in dict(RULITH_HIP_GATES, **RULITH_QSA_GATES).items():
            self.assertEqual(baseline[k], v)
        self.assertNotIn("GGML_CUDA_ENABLE_UNIFIED_MEMORY", env)
        self.assertEqual(baseline["LLAMA_TRUNK_DECODE_Q6K"], "0")
        self.assertEqual(baseline["LLAMA_QSA_QUERY_STRIP"], "512")
        self.assertEqual(baseline["STRIX_SPEC_DRAFT_CAP"], "1")
        for phase, keys in (("no-gather", {"LLAMA_QSA_DECODE_GATHER"}),
                            ("no-mtp-qsa", {"LLAMA_MTP_QSA", "LLAMA_MTP_INDEX_SHARE"}),
                            ("no-indexshare", {"LLAMA_MTP_INDEX_SHARE"})):
            _, controls = child_env({}, phase, "fixed1")
            self.assertEqual({k for k in baseline if baseline[k] != controls[k]}, keys)
        _, no_share = child_env({}, "no-indexshare", "fixed1")
        _, small = child_env({}, "mtp-min1-no-share", "fixed1")
        self.assertEqual({k for k in no_share if no_share[k] != small[k]}, {"LLAMA_MTP_QSA_MIN_T"})

    def test_kernel_phase_isolation_and_check_controls(self):
        cases = {
            "q8-compact-moe": {"Q4R_Q8_COMPACT_MOE": "1"},
            "q8-expert-reuse": {"Q4R_Q8_EXPERT_REUSE": "1"},
            "q8-expert-fused": {"Q4R_Q8_EXPERT_REUSE": "1", "Q4R_Q8_EXPERT_REUSE_FUSED": "1"},
            "q8-expert-narrow": {"Q4R_Q8_EXPERT_REUSE":"1","Q4R_Q8_REUSE_NARROW":"1"},
            "q8-expert-narrow-fused": {"Q4R_Q8_EXPERT_REUSE":"1","Q4R_Q8_EXPERT_REUSE_FUSED":"1","Q4R_Q8_REUSE_NARROW":"1"},
            "q8-expert-narrow-check": {"Q4R_Q8_EXPERT_REUSE":"1","Q4R_Q8_REUSE_NARROW":"1",
                                       "Q4R_Q8_EXPERT_REUSE_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
            "q8-expert-narrow-fused-check": {"Q4R_Q8_EXPERT_REUSE":"1","Q4R_Q8_EXPERT_REUSE_FUSED":"1",
                                             "Q4R_Q8_REUSE_NARROW":"1","Q4R_Q8_EXPERT_REUSE_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
            "qsa-direct-prefill": {"Q4R_QSA_DIRECT_PREFILL": "1"},
            "qsa-wave32-decode": {"Q4R_QSA_WAVE32_DECODE": "1"},
            "qsa-wave32-decode-check": {"Q4R_QSA_WAVE32_DECODE":"1","Q4R_QSA_WAVE32_DECODE_CHECK":"1",
                                        "GGML_CUDA_DISABLE_GRAPHS":"1"},
            "q8-expert-reuse-check": {"Q4R_Q8_EXPERT_REUSE": "1", "Q4R_Q8_EXPERT_REUSE_CHECK": "1",
                                      "GGML_CUDA_DISABLE_GRAPHS": "1"},
            "q8-expert-fused-check": {"Q4R_Q8_EXPERT_REUSE": "1", "Q4R_Q8_EXPERT_REUSE_FUSED": "1",
                                      "Q4R_Q8_EXPERT_REUSE_CHECK": "1", "GGML_CUDA_DISABLE_GRAPHS": "1"},
            "qsa-direct-prefill-check": {"Q4R_QSA_DIRECT_PREFILL": "1", "Q4R_QSA_DIRECT_PREFILL_CHECK": "1",
                                         "GGML_CUDA_DISABLE_GRAPHS": "1"},
        }
        for phase, extra in cases.items():
            for mode in ("fixed4", "dflash7", "dualadaptive"):
                validate_cell(phase,mode,"greedy")
                _, baseline=child_env({}, "baseline", mode)
                env, actual=child_env({"Q4R_Q8_EXPERT_REUSE_FUSED":"bad", "GGML_CUDA_DISABLE_GRAPHS":"bad"},phase,mode)
                self.assertEqual(actual,dict(baseline,**extra))
                self.assertNotIn("bad",env.values())
            if phase.endswith("-check"):
                with self.assertRaises(ValueError):
                    validate_cell(phase,"fixed4","sampled")
            if phase.startswith("q8-expert-"):
                with self.assertRaises(ValueError):
                    validate_cell(phase,"off","greedy")
            else:
                validate_cell(phase,"off","greedy")

    def test_ple_phase_isolation(self):
        for phase, extra in (
            ("ple-io-pool", {"Q4R_PLE_IO_POOL":"1"}),
            ("ple-tail", {"Q4R_PLE_KEEP_TAIL":"1"}),
            ("ple-hash-prefix", {"Q4R_PLE_HASH_PREFIX":"1"}),
            ("ple-combined", {"Q4R_PLE_IO_POOL":"1","Q4R_PLE_KEEP_TAIL":"1","Q4R_PLE_HASH_PREFIX":"1"}),
            ("ple-small-direct",{"Q4R_PLE_DIRECT_SINGLE":"1"}),
            ("ple-gather-scratch",{"Q4R_PLE_GATHER_SCRATCH":"1"}),
            ("ple-small-combined",{"Q4R_PLE_DIRECT_SINGLE":"1","Q4R_PLE_GATHER_SCRATCH":"1"}),
            ("ple-all",{"Q4R_PLE_IO_POOL":"1","Q4R_PLE_KEEP_TAIL":"1","Q4R_PLE_HASH_PREFIX":"1",
                        "Q4R_PLE_DIRECT_SINGLE":"1","Q4R_PLE_GATHER_SCRATCH":"1"}),
        ):
            for mode in ("off","fixed4","dflash7","dualadaptive"):
                validate_cell(phase,mode,"greedy")
                _, baseline=child_env({}, "baseline", mode)
                _, controls=child_env({"Q4R_PLE_IO_POOL":"bad","Q4R_PLE_HASH_PREFIX":"bad",
                                      "Q4R_PLE_KEEP_TAIL":"bad","Q4R_PLE_DIRECT_SINGLE":"bad",
                                      "Q4R_PLE_GATHER_SCRATCH":"bad"}, phase,mode)
                self.assertEqual(controls,dict(baseline,**extra))

    def test_embedded_mtp_baseline_is_explicit_and_never_uses_sidecar(self):
        from run_matrix import validate_mtp_source,proposer_source,validate_embedded_runtime
        args=SimpleNamespace(server="llama-server.exe",model="model.gguf",head=None,dflash_head=None,
            port=19081,batch=2048,ubatch=512,mtp_source="embedded",phase="baseline",modes=["off","fixed2"])
        self.assertEqual(validate_mtp_source(args),"embedded")
        argv=command(args,"fixed2")
        self.assertEqual(argv[argv.index("--spec-type")+1],"draft-mtp")
        self.assertNotIn("--spec-draft-model",argv)
        self.assertEqual(argv[argv.index("--spec-draft-n-max")+1],"2")
        self.assertEqual(proposer_source("off","embedded"),"off")
        self.assertEqual(proposer_source("fixed2","embedded"),"embedded")
        self.assertNotIn("--spec-draft-model",command(args,"off"))
        for changes in ({"head":"head.gguf"},{"dflash_head":"d.gguf"},
                        {"phase":"auto-profile-integer"},{"modes":["adaptive"]},{"modes":["dualadaptive"]}):
            bad=SimpleNamespace(**(vars(args)|changes))
            with self.assertRaises(ValueError):validate_mtp_source(bad)
        args.phase="auto-profile-lowbit"
        self.assertEqual(validate_mtp_source(args),"embedded")
        for mode in ("off","fixed2"):
            auto=command(args,mode)
            self.assertIn("--no-mmproj",auto)
            self.assertNotIn("--spec-draft-model",auto)
        runtime=dict(schema=1,state="LOCAL_RUNTIME_MATCHES_MANIFEST",test_id="Test18",files=300,bytes=1000000,
                     manifest_sha256="a"*64,runtime_sha256="b"*64)
        validate_embedded_runtime("embedded",args.phase,runtime)
        for invalid in (None,dict(runtime,test_id="Test17"),dict(runtime,manifest_sha256="wrong")):
            with self.assertRaises(ValueError):validate_embedded_runtime("embedded",args.phase,invalid)
        args.mtp_source="sidecar"
        with self.assertRaises(ValueError):validate_mtp_source(args)
        with self.assertRaises(ValueError):command(args,"fixed2")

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
        self.assertEqual(on[on.index("--spec-draft-p-min") + 1], "0")
        self.assertEqual(off[off.index("--fit") + 1], "off")

    def test_longer_draft_caps(self):
        args = SimpleNamespace(server="llama-server.exe", model="model.gguf",
                               head="head.gguf", port=19081, batch=2048, ubatch=2048)
        for mode in ("fixed3", "fixed4", "fixed5", "fixed6", "fixed7"):
            _, controls = child_env({}, "baseline", mode)
            argv = command(args, mode)
            self.assertEqual(controls["STRIX_SPEC_DRAFT_CAP"], mode[-1])
            self.assertEqual(controls["STRIX_SPEC_DRAFT_BY_SLOTS"], mode[-1])
            self.assertEqual(argv[argv.index("--spec-draft-n-max") + 1], mode[-1])

    def test_adaptive_isolated_and_explicit(self):
        args = SimpleNamespace(server="llama-server.exe", model="model.gguf",
                               head="head.gguf", port=19081, batch=2048, ubatch=2048)
        env, c = child_env({"q4r_single_adapt": "1"}, "baseline", "fixed2")
        self.assertNotIn("q4r_single_adapt", env)
        self.assertEqual(c["Q4R_SINGLE_ADAPT"], "0")
        self.assertEqual(c["STRIX_SPEC_ADAPT"], "0")
        _, c = child_env({}, "baseline", "adaptive")
        self.assertEqual(c["Q4R_SINGLE_ADAPT"], "1")
        self.assertEqual(c["STRIX_SPEC_ADAPT"], "1")
        self.assertEqual(c["STRIX_SPEC_DRAFT_CAP"], "4")
        self.assertEqual(c["STRIX_SPEC_DRAFT_BY_SLOTS"], "2")
        self.assertNotIn("Q4R_TRACE_GRAPH", c)
        argv = command(args, "adaptive")
        self.assertEqual(argv[argv.index("--spec-draft-n-max") + 1], "4")
        _, profile = child_env({}, "baseline", "adaptive", True)
        self.assertEqual(profile["Q4R_TRACE_GRAPH"], "1")
        self.assertEqual(profile["Q4R_TRACE_BACKEND"], "1")

    def test_copy_ablation_isolated(self):
        env, baseline = child_env({"Q4R_MTP_NO_HISTORY_COPY":"1"}, "baseline", "fixed2")
        self.assertEqual(env["Q4R_MTP_NO_HISTORY_COPY"], "0")
        _, c = child_env({}, "mtp-no-history-copy", "fixed2")
        self.assertEqual({k for k in c if c[k] != baseline[k]}, {"Q4R_MTP_NO_HISTORY_COPY"})
        self.assertEqual(c["Q4R_MTP_NO_HISTORY_COPY"], "1")

    def test_gdn_ablation_isolated(self):
        for mode in ("off", "fixed4", "fixed7"):
            env, baseline = child_env({"STRIX_GDN_ACC":"999","STRIX_GDN_LAZY":"0"}, "baseline", mode)
            self.assertNotIn("STRIX_GDN_ACC", env)
            self.assertNotIn("STRIX_GDN_LAZY", env)
            for phase, key, value in (("gdn-no-lazy", "STRIX_GDN_LAZY", "0"),
                                      ("gdn-acc16", "STRIX_GDN_ACC", "16"),
                                      ("gdn-acc24", "STRIX_GDN_ACC", "24")):
                _, c = child_env({}, phase, mode)
                self.assertEqual(set(c) - set(baseline), {key})
                self.assertEqual(c[key], value)
                self.assertEqual({k:c[k] for k in baseline}, baseline)

    def test_dflash_command_and_isolation(self):
        args = SimpleNamespace(server="llama-server.exe", model="model.gguf",
                               head="mtp.gguf", dflash_head="dflash.gguf", port=19081,
                               batch=2048, ubatch=2048)
        for width in range(1,8):
            mode = f"dflash{width}"
            env, controls = child_env({"LLAMA_MTP_QSA":"1", "Q4R_SINGLE_ADAPT":"1"}, "baseline", mode)
            self.assertFalse(any(k.startswith("LLAMA_MTP_") for k in env))
            self.assertEqual(controls["Q4R_SINGLE_ADAPT"],"0")
            self.assertEqual(controls["Q4R_MTP_NO_HISTORY_COPY"],"0")
            argv = command(args, mode)
            self.assertEqual(argv[argv.index("--spec-type")+1], "draft-dflash")
            self.assertEqual(argv[argv.index("--spec-draft-model")+1], "dflash.gguf")
            self.assertEqual(argv[argv.index("--spec-draft-n-max")+1], str(width))

    def test_dflash_anchor_phase_isolation(self):
        env, baseline = child_env({"Q4R_DFLASH_SKIP_ANCHOR":"1"}, "baseline", "dflash7")
        self.assertNotIn("Q4R_DFLASH_SKIP_ANCHOR",env)
        _, phase = child_env({}, "dflash-no-anchor", "dflash7")
        self.assertEqual(set(phase)-set(baseline),{"Q4R_DFLASH_SKIP_ANCHOR"})
        self.assertEqual(phase["Q4R_DFLASH_SKIP_ANCHOR"],"1")
        self.assertEqual({k:phase[k] for k in baseline},baseline)

    def test_split_width_and_adaptive_controls(self):
        args = SimpleNamespace(server="llama-server.exe", model="model.gguf",
                               head="mtp.gguf", dflash_head="df.gguf", port=19081,batch=2048,ubatch=2048)
        for width in range(1,7):
            mode = f"dflash7v{width}"
            _, c = child_env({}, "baseline", mode)
            self.assertEqual(c["STRIX_SPEC_DRAFT_CAP"],str(width))
            argv = command(args, mode)
            self.assertEqual(argv[argv.index("--spec-draft-n-max")+1],"7")
            validate_cell("dflash-short-block",mode,"greedy")
            with self.assertRaises(ValueError):
                validate_cell("dflash-short-block",mode,"sampled")
        _, c = child_env({}, "dflash-combined", "dflashadaptive")
        self.assertEqual(c["Q4R_DFLASH_ADAPT"],"1")
        self.assertEqual(c["STRIX_SPEC_DRAFT_CAP"],"7")
        self.assertEqual(c["Q4R_DFLASH_SHORT_BLOCK"],"1")
        self.assertEqual(c["Q4R_DFLASH_SKIP_ANCHOR"],"1")
        for mode in ("adaptive","dflashadaptive"):
            with self.assertRaises(ValueError):
                validate_cell("baseline",mode,"sampled")
        for mode in ("off","fixed4","dflash7"):
            with self.assertRaises(ValueError):
                validate_cell("dflash-short-block",mode,"greedy")

    def test_qsa_and_share_ablation_controls(self):
        _, base = child_env({}, "baseline", "fixed4")
        for phase,key,value in (("qsa-no-block-cache","LLAMA_QSA_BLOCK_KEY_CACHE","0"),
                                ("qsa-no-fused-gather","STRIX_FA_GATHER","0"),
                                ("qsa-strip256","LLAMA_QSA_QUERY_STRIP","256"),
                                ("mtp-share-refresh64","LLAMA_MTP_INDEX_SHARE_REFRESH","64"),
                                ("mtp-share-refresh128","LLAMA_MTP_INDEX_SHARE_REFRESH","128"),
                                ("mtp-share-min16k","LLAMA_MTP_INDEX_SHARE_MIN_KV","16384")):
            _, c = child_env({key:"invalid"},phase,"fixed4")
            self.assertEqual({k for k in c if c[k]!=base.get(k)}, {key})
            self.assertEqual(c[key],value)

    def test_scoped_profile_without_global_forcing(self):
        env, controls = child_env({"LLAMA_MTP_QSA":"0","LLAMA_MTP_INDEX_SHARE":"0","Q4R_QSA_PROFILE":"0"},
                                  "mtp-scoped-profile","fixed4")
        self.assertNotIn("LLAMA_MTP_QSA",env)
        self.assertNotIn("LLAMA_MTP_INDEX_SHARE",env)
        self.assertEqual(controls["Q4R_QSA_PROFILE"],"1")
        _, base = child_env({},"baseline","fixed4")
        self.assertEqual({k:v for k,v in base.items() if k not in ("LLAMA_MTP_QSA","LLAMA_MTP_INDEX_SHARE")},
                         {k:v for k,v in controls.items() if k!="Q4R_QSA_PROFILE"})
        for mode in ("off","dflash7"):
            with self.assertRaises(ValueError):
                validate_cell("mtp-scoped-profile",mode,"greedy")

    def test_dual_command_controls_and_private_path(self):
        args=SimpleNamespace(server="llama-server.exe", model="model.gguf", head="mtp.gguf",
                             dflash_head="private df.gguf",port=19081,batch=2048,ubatch=2048)
        env,c=child_env({"Q4R_DMTP_DFLASH_MODEL":"inherited"}, "dual-combined", "dualadaptive")
        self.assertNotIn("Q4R_DMTP_DFLASH_MODEL",env)
        self.assertEqual(c["Q4R_DMTP_EXPERIMENT"],"1")
        self.assertEqual(c["STRIX_SPEC_ADAPT"],"0")
        self.assertEqual(c["STRIX_SPEC_DRAFT_CAP"],"7")
        bind_private_sidecar(env,"dualadaptive",args.dflash_head)
        self.assertEqual(env["Q4R_DMTP_DFLASH_MODEL"],args.dflash_head)
        self.assertNotIn("Q4R_DMTP_DFLASH_MODEL",c)
        argv=command(args,"dualadaptive")
        self.assertEqual(argv[argv.index("--spec-type")+1],"draft-mtp")
        self.assertEqual(argv[argv.index("--spec-draft-model")+1],"mtp.gguf")
        self.assertEqual(argv[argv.index("--spec-draft-n-max")+1],"7")
        self.assertEqual(argv[argv.index("--temp")+1],"0")
        self.assertIn("--no-mmproj",argv)
        self.assertNotIn(args.dflash_head,argv)
        validate_cell("dual-combined","dualadaptive","greedy")
        for phase,mode,sampling in (("baseline","dualadaptive","sampled"),
                                    ("dual-combined","fixed7","greedy"),
                                    ("dflash-short-block","dualadaptive","greedy")):
            with self.assertRaises(ValueError):validate_cell(phase,mode,sampling)
        with self.assertRaises(ValueError):bind_private_sidecar({},"dualadaptive",None)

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
