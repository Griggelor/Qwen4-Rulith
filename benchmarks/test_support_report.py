import json
import unittest
from support_report import summarize, require_feature_evidence


class SupportReportTests(unittest.TestCase):
    def test_role_aware_qsa_routes_and_legacy_evidence_remain_distinct(self):
        graph="Q4R_QSA_GRAPH schema=1 route=gather layer=3 cells=200000 selected=2051 queries=1 streams=1 gather_on=1 gather_ok=1 gather_max=32 fa=1 offload=1 k_type=8 v_type=8 v_trans=0 head=256"
        score="Q4R_QSA_SCORE_DISPATCH schema=1 route=wave32_pair blocks=50000 queries=2 variant=1 enabled=1 rdna35=1 wave=32 layout=0 membership=0 bench=0 dpp=1"
        v2=lambda line,role:line.replace("schema=1 route=",f"schema=2 role={role} route=")
        selection="Q4R_QSA_SELECT schema=1 role=mtp route=dense layer=40 cells=200000 batch=1 ratio=4 width=2051 min_batch=128"
        score_graph="Q4R_QSA_SCORE_GRAPH schema=1 role=target route=matmul blocks=50000 queries=2 cache=0 compact=1"
        matcher="Q4R_QSA_MATCH schema=1 role=target stage=gather route=declined blocks=50000 qrows=0"
        report=summarize([graph,v2(graph,"target"),v2(graph,"mtp"),v2(score,"target"),v2(score,"mtp"),v2(score,"unknown"),
                          selection,score_graph,matcher,matcher.replace("stage=gather","stage=matmul"),
                          selection.replace("role=mtp","role=target"),
                          v2(graph,"unknown"),v2(score,"private-secret"),matcher+" private-secret"])
        counts=report["marker_counts"]; shapes=report["last_shapes"]
        self.assertEqual(counts["qsa.graph.gather.band2.single"],1)
        self.assertEqual(counts["qsa.graph.target.gather.band2.single"],1)
        self.assertEqual(counts["qsa.graph.mtp.gather.band2.single"],1)
        self.assertEqual(counts["qsa.score_dispatch.target.wave32_pair.band3.multi"],1)
        self.assertEqual(counts["qsa.score_dispatch.mtp.wave32_pair.band3.multi"],1)
        self.assertEqual(shapes["qsa.score_dispatch.unknown.wave32_pair.band3.multi"]["role"],"unknown")
        self.assertEqual(counts["qsa.select.mtp.dense.band2.single"],1)
        self.assertEqual(counts["qsa.score_graph.target.matmul.band3.cache0.compact1.multi"],1)
        self.assertEqual(counts["qsa.match.target.gather.declined.band3.unknown"],1)
        self.assertEqual(counts["qsa.route_invalid"],5)
        self.assertNotIn("private-secret",json.dumps(report))
        from test16_intake import assess
        intake=assess(report,"qwen4")
        self.assertIn("qsa.match.target.gather.declined.band3.unknown",intake["observed_dispatch_markers"])
        self.assertIn("MALFORMED_KNOWN_MARKERS",intake["issues"])
        self.assertEqual(intake["physical_parity"],"NOT_ESTABLISHED")

    def test_ordinary_qsa_routes_and_restore_are_bounded_numeric_observations(self):
        graph="Q4R_QSA_GRAPH schema=1 route=gather layer=3 cells=200000 selected=2048 queries=1 streams=1 gather_on=1 gather_ok=1 gather_max=32 fa=1 offload=1 k_type=8 v_type=8 v_trans=0 head=256"
        score="Q4R_QSA_SCORE_DISPATCH schema=1 route=legacy blocks=50000 queries=2 variant=1 enabled=1 rdna35=1 wave=32 layout=0 membership=1 bench=0 dpp=0"
        report=summarize(["private-prefix "+graph,graph.replace("cells=200000","cells=300000"),
            score,score.replace("route=legacy","route=wave32_pair").replace("dpp=0","dpp=1"),
            score.replace("dpp=0","dpp=1"),graph+" private-tail",
            "Q4R_QSA_RESTORE_LAYOUT schema=1 ranked=1"])
        counts=report["marker_counts"];shapes=report["last_shapes"]
        self.assertEqual(counts["qsa.graph.gather.band2.single"],1)
        self.assertEqual(shapes["qsa.graph.gather.band3.single"]["cells"],300000)
        self.assertEqual(counts["qsa.score_dispatch.legacy.band3.multi"],1)
        self.assertEqual(shapes["qsa.score_dispatch.wave32_pair.band3.multi"]["dpp"],1)
        self.assertEqual(counts["qsa.route_invalid"],2)
        self.assertEqual(counts["qsa.restore_layout_ranked"],1)
        self.assertNotIn("private-",json.dumps(report))
        from test16_intake import assess
        intake=assess(report,"qwen4")
        self.assertIn("MALFORMED_KNOWN_MARKERS",intake["issues"])
        self.assertIn("qsa.score_dispatch.legacy.band3.multi",intake["observed_dispatch_markers"])
        self.assertEqual(intake["physical_parity"],"NOT_ESTABLISHED")

    def test_native_kernel_dispatch_and_parity_evidence(self):
        compact = "Q4R_Q8_COMPACT_MOE J=64 tokens=512 K=2048 M=512 experts=256 picks=8 rect_blocks=200 compact_blocks=100"
        reuse = "Q4R_Q8_EXPERT_REUSE active=1 tokens=4 K=2048 M=512 experts=256 picks=8 fused=0 shared=0"
        fused = reuse.replace("fused=0 shared=0","fused=1 shared=1")
        qsa = "Q4R_QSA_DIRECT_PREFILL active=1 blocks=50000 queries=512 avoided_f32_gather_bytes=25600000"
        check = "Q4R_Q8_EXPERT_REUSE_CHECK pass=1 fused=0 shared=0"
        fused_check = check.replace("fused=0 shared=0","fused=1 shared=1")
        qsa_check = "Q4R_QSA_DIRECT_PREFILL_CHECK pass=1"
        for phase, lines in (
            ("q8-compact-moe",[compact]), ("q8-expert-reuse",[reuse]), ("q8-expert-fused",[fused]),
            ("qsa-direct-prefill",[qsa]), ("q8-expert-reuse-check",[reuse,check]),
            ("q8-expert-fused-check",[fused,fused_check]), ("qsa-direct-prefill-check",[qsa,qsa_check])):
            with self.subTest(phase=phase):
                report=summarize(lines)
                require_feature_evidence(report,"fixed4",phase)
                for i in range(len(lines)):
                    with self.assertRaises(ValueError):
                        require_feature_evidence(summarize(lines[:i]+lines[i+1:]),"fixed4",phase)
                with self.assertRaises(ValueError):
                    require_feature_evidence(summarize(lines+["Q4R_Q8_EXPERT_REUSE_CHECK mismatch kind=routed tokens=4 K=2048 M=512"]),"fixed4",phase)
        for phase,line in (
            ("q8-compact-moe",compact.replace("tokens=512","tokens=8")),
            ("q8-compact-moe",compact.replace("M=512","M=513")),
            ("q8-expert-reuse",reuse.replace("fused=0 shared=0","fused=0 shared=1")),
            ("q8-expert-fused",reuse),
            ("qsa-direct-prefill",qsa.replace("25600000","25600001")),
            ("qsa-direct-prefill",qsa+" /private/path")):
            with self.subTest(line=line),self.assertRaises(ValueError):
                require_feature_evidence(summarize([line]),"fixed4",phase)
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([reuse,fused]),"fixed4","q8-expert-reuse")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([reuse,check]),"fixed4","q8-expert-reuse")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([fused,check]),"fixed4","q8-expert-fused-check")
        report=summarize([fused,fused_check,qsa])
        self.assertEqual(report["marker_counts"]["q8.reuse.shared"],1)
        self.assertEqual(report["marker_counts"]["q8.check.shared"],1)
        self.assertEqual(report["last_shapes"]["qsa.direct_prefill"]["avoided_f32_gather_bytes"],25600000)

    def test_markers_and_privacy(self):
        r = summarize([
            "private prompt with path C:/secret.txt",
            "C:/private/ log Q4R_ADAPT reset ctx=200000 band=4 sampled=1",
            "srv Q4R_ADAPT cap=2 max=4 probe=1 tok_ms=-1.0000,0.0500,-1.0000,-1.0000 samples=0,3,0,0 step=456",
            "Q4R_GRAPH qsa layer=3 route=gather batch=1 query=1 kv_cells=200000 selected=2048",
            "Q4R_BACKEND fattn route=qsa device=0 sample=1 q0=256 q1=1 indices=1",
            "Q4R_ADAPT cap=3 max=2 probe=1 tok_ms=-1.0000,0.0500,-1.0000,-1.0000 samples=0,3,0,0 step=456",
            "Q4R_GRAPH qsa layer=3 route=private_secret batch=1",
        ])
        self.assertTrue(r["adaptive_observed"])
        self.assertEqual(r["marker_counts"]["adaptive.cap2"], 1)
        self.assertEqual(r["last_shapes"]["graph.qsa.gather"]["kv_cells"], 200000)
        self.assertEqual(r["last_shapes"]["backend.fattn.qsa"]["q0"], 256)
        self.assertEqual(r["ignored_markers"], 2)
        self.assertNotIn("secret", json.dumps(r))
        self.assertNotIn("C:/", json.dumps(r))

    def test_actual_fused_and_share_and_copy(self):
        r = summarize(["Q4R_MTP_COPY skipped=1 ctx=200000", 
                       "Q4R_GRAPH mtp_share layer=4 batch=1 idx_cells=200000",
                       "Q4R_GRAPH mtp_catchup layer=4 capture=1 batch=4 idx_cells=200000",
                       "Q4R_BACKEND fattn route=fused_gather_tile device=0 sample=2 q0=256 q1=1"])
        self.assertEqual(r["marker_counts"]["mtp.history_copy_skipped"], 1)
        self.assertEqual(r["last_shapes"]["graph.mtp_catchup"]["capture"], 1)
        self.assertEqual(r["last_shapes"]["backend.fattn.fused_gather_tile"]["q0"], 256)
        self.assertEqual(r["ignored_markers"], 0)

    def test_startup_profile(self):
        r = summarize(["srv Q4R_PROFILE schema=1 eligible=1 target=1 head=1 mtp_only=1 slots=1 mmproj=0 adapt=1 history=1 master=-1 ctx=262144 batch=2048 ubatch=512 kv_k=8 kv_v=8 draft_k=1 draft_v=1 gpu_layers=999 draft_max=4 qsa_env=-1 gather_env=1 share_env=1 mtp_qsa_env=1"])
        self.assertEqual(r["last_shapes"]["profile"]["ctx"], 262144)
        self.assertEqual(r["last_shapes"]["profile"]["qsa_env"], -1)
        self.assertEqual(r["last_shapes"]["profile"]["history"], 1)

    def test_dflash_marker_exact(self):
        line = "Q4R_DFLASH_FEATURE mixed=1 selector=16 layers=5 block=8 causal=1"
        self.assertTrue(summarize(["srv "+line])["dflash2_mixed_observed"])
        self.assertFalse(summarize([line.replace("mixed=1","mixed=0")])["dflash2_mixed_observed"])
        self.assertFalse(summarize([line.replace("layers=5","layers=4")])["dflash2_mixed_observed"])
        self.assertFalse(summarize([line+" /private/path"])["dflash2_mixed_observed"])

    def test_dflash_anchor_marker(self):
        r = summarize(["Q4R_DFLASH_ANCHOR skipped=1 rows=8 projected=7",
                       "Q4R_DFLASH_ANCHOR skipped=1 rows=8 projected=6"])
        self.assertEqual(r["marker_counts"]["dflash.anchor_skipped"],1)
        self.assertEqual(r["last_shapes"]["dflash.anchor_skipped"]["projected"],7)
        self.assertEqual(r["ignored_markers"],1)

    def test_width_and_adaptation_evidence(self):
        feature = "Q4R_DFLASH_FEATURE mixed=1 selector=16 layers=5 block=8 causal=1"
        reset = "Q4R_ADAPT reset ctx=200000 band=4 sampled=0"
        cap = ("Q4R_DFLASH_ADAPT cap=5 max=7 probe=1 tok_ms=" +
               ",".join(["0.1000"]*7)+" samples="+",".join(["2"]*7)+" step=42")
        r = summarize([feature,reset,cap,"Q4R_DFLASH_WIDTH configured=7 requested=3 actual=3",
                       "Q4R_DFLASH_WIDTH configured=7 requested=2 actual=1",
                       "Q4R_DFLASH_ANCHOR skipped=1 rows=4 projected=3"])
        self.assertTrue(r["dflash_adaptive_observed"])
        self.assertEqual(r["dflash_short_widths"],[[7,3,3]])
        require_feature_evidence(r,"dflash7v3","dflash-combined")
        require_feature_evidence(r,"dflashadaptive","dflash-short-block")
        with self.assertRaises(ValueError):
            require_feature_evidence(r,"dflash7v2","dflash-short-block")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([feature,cap]),"dflashadaptive","baseline")
        self.assertEqual(r["ignored_markers"],1)

    def test_scoped_qsa_profile_gate(self):
        marker = "Q4R_QSA_PROFILE eligible=1 automatic=1 mtp_qsa=1 indexshare=1 nextn=1"
        target = "Q4R_QSA_PROFILE eligible=0 automatic=0 mtp_qsa=0 indexshare=0 nextn=0"
        report = summarize([marker,target])
        self.assertTrue(report["qsa_scoped_observed"])
        require_feature_evidence(report,"fixed4","mtp-scoped-profile")
        for bad in (target,marker.replace("mtp_qsa=1","mtp_qsa=0"),
                    marker.replace("automatic=1","automatic=0"),
                    marker.replace("eligible=1","eligible=0"),
                    marker+" private/path"):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize([bad]),"fixed4","mtp-scoped-profile")

    def test_feature_batch_evidence(self):
        feature = "Q4R_DFLASH_FEATURE mixed=1 selector=16 layers=5 block=8 causal=1"
        marker = "Q4R_DFLASH_FEATURE_BATCH rows=8192 layers=5 chunks=16"
        r = summarize([feature,marker])
        require_feature_evidence(r,"dflash7","dflash-feature-batch")
        self.assertEqual(r["last_shapes"]["dflash.feature_batch"],dict(rows=8192,layers=5,chunks=16))
        for bad in (marker+" private/path", marker.replace("chunks=16","chunks=9000"),
                    marker.replace("layers=5","layers=4")):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize([feature,bad]),"dflash7","dflash-feature-batch")

    def test_swa_trim_marker(self):
        good="Q4R_DFLASH_SWA_TRIM active=1 window=2048 prefix=200000"
        r=summarize([good,good+" private/path",good.replace("window=2048","window=1024")])
        self.assertEqual(r["marker_counts"]["dflash.swa_trim"],1)
        self.assertEqual(r["last_shapes"]["dflash.swa_trim"],dict(window=2048,prefix=200000))
        self.assertEqual(r["ignored_markers"],2)

    def test_actual_dual_owners_and_fast_path_evidence(self):
        ready="Q4R_DUAL_READY contexts=2 drivers=2 ready=1 resident=1"
        feature="Q4R_DFLASH_FEATURE mixed=1 selector=16 layers=5 block=8 causal=1"
        ar="Q4R_DUAL_CYCLE owner=0 width=0 proposed=0 accepted=0 emitted=1 ctx=200000 us=10000"
        mtp="Q4R_DUAL_CYCLE owner=1 width=4 proposed=4 accepted=2 emitted=3 ctx=200001 us=15000"
        df="Q4R_DUAL_CYCLE owner=2 width=7 proposed=7 accepted=5 emitted=6 ctx=200004 us=18000"
        trim="Q4R_DFLASH_SWA_TRIM active=1 window=2048 prefix=200004"
        ring="Q4R_DFLASH_RING_PREFILL requested=1 active=1 window=2048 floor=197888 prompt=200000"
        baseline=[ready,feature,ar,mtp,df]
        for i in range(len(baseline)):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(baseline[:i]+baseline[i+1:]),"dualadaptive","baseline")
        r=summarize(baseline+[trim,ring])
        require_feature_evidence(r,"dualadaptive","baseline")
        require_feature_evidence(r,"dualadaptive","dual-swa-trim")
        require_feature_evidence(r,"dualadaptive","dual-ring-prefill")
        with self.assertRaises(ValueError):
            require_feature_evidence(r,"dualadaptive","dual-combined")
        extras=["Q4R_DFLASH_FEATURE_BATCH rows=8192 layers=5 chunks=4",
                "Q4R_DFLASH_ANCHOR skipped=1 rows=8 projected=7",
                "Q4R_DFLASH_WIDTH configured=7 requested=3 actual=3"]
        require_feature_evidence(summarize(baseline+[trim,ring]+extras),"dualadaptive","dual-combined")
        for bad in (df.replace("accepted=5","accepted=8"),df+" private/path",
                    df.replace("owner=2","owner=0"),df.replace("proposed=7","proposed=0").replace("accepted=5","accepted=0").replace("emitted=6","emitted=1")):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(baseline[:-1]+[bad]),"dualadaptive","baseline")

    def test_narrow_q8_capacity_and_fusion_evidence(self):
        reuse="Q4R_Q8_EXPERT_REUSE active=1 tokens=2 K=2048 M=512 experts=256 picks=8 fused=0 shared=0"
        check="Q4R_Q8_EXPERT_REUSE_CHECK pass=1 fused=0 shared=0"
        two="Q4R_Q8_REUSE_NARROW active=1 tokens=2 capacity=2 fused=0 shared=0"
        four=two.replace("tokens=2 capacity=2","tokens=3 capacity=4")
        c2="Q4R_Q8_REUSE_NARROW_CHECK pass=1 capacity=2 fused=0 shared=0"
        c4=c2.replace("capacity=2","capacity=4")
        require_feature_evidence(summarize([reuse,two]),"fixed1","q8-expert-narrow")
        require_feature_evidence(summarize([reuse,check,two,four,c2,c4]),"fixed3","q8-expert-narrow-check")
        for lines in ([reuse,check,two,four,c2], [reuse,check,two,c4],
                      [reuse,check,two,c2,c4], [reuse,check,c2],
                      [reuse,check,two.replace("tokens=2","tokens=3"),c2]):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(lines),"fixed3","q8-expert-narrow-check")
        for lines,phase in (([reuse,two,c2],"q8-expert-narrow"),([reuse,two],"q8-expert-reuse"),
                            ([reuse,two],"q8-expert-narrow-fused"),([reuse,two+" private/path"],"q8-expert-narrow")):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(lines),"fixed1",phase)
        shared=lambda x:x.replace("fused=0 shared=0","fused=1 shared=1")
        require_feature_evidence(summarize([reuse,two,shared(reuse),shared(four)]),"fixed3","q8-expert-narrow-fused")
        require_feature_evidence(summarize([reuse,check,two,c2,shared(reuse),shared(check),shared(four),shared(c4)]),
                                 "fixed3","q8-expert-narrow-fused-check")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([reuse,two,shared(reuse),shared(four)]),"fixed3","q8-expert-narrow")

    def test_wave32_actual_activation_and_bitwise_gate(self):
        marker="Q4R_QSA_WAVE32_DECODE active=1 blocks=6250 queries=5 waves_per_block=8"
        check="Q4R_QSA_WAVE32_DECODE_CHECK pass=1"
        require_feature_evidence(summarize([marker]),"fixed4","qsa-wave32-decode")
        require_feature_evidence(summarize([marker,check]),"fixed4","qsa-wave32-decode-check")
        for bad in (marker.replace("blocks=6250","blocks=2047"),
                    marker.replace("queries=5","queries=9"),
                    marker.replace("waves_per_block=8","waves_per_block=4"),marker+" /private/path"):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize([bad]),"fixed4","qsa-wave32-decode")
        for lines in ([marker], [check], [marker,check,"Q4R_QSA_WAVE32_DECODE_CHECK mismatch blocks=6250 queries=5"]):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(lines),"fixed4","qsa-wave32-decode-check")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([marker,check]),"fixed4","qsa-wave32-decode")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([marker,"Q4R_QSA_DIRECT_PREFILL active=1 blocks=6250 queries=512 avoided_f32_gather_bytes=3200000"]),"fixed4","qsa-wave32-decode")

    def test_flash_compact_and_descriptor_scan(self):
        compact="Q4R_FLASH_COMPACT_MOE type=12 J=16 tokens=128 K=2560 M=640 experts=512 picks=10 rect_blocks=5120 compact_blocks=800"
        scan="Q4R_MOE_DESCRIPTOR_SCAN active=1 experts=512 J=16 slots=592"
        check="Q4R_MOE_DESCRIPTOR_SCAN_CHECK pass=1 experts=512 J=16"
        require_feature_evidence(summarize([compact]),"off","flash-compact-moe",expected_family=2)
        require_feature_evidence(summarize([compact,scan]),"off","flash-compact-scan",expected_family=2)
        require_feature_evidence(summarize([compact,scan,check]),"off","flash-compact-scan-check",expected_family=2)
        for lines,phase,family in (([compact],"flash-compact-moe",1),
            ([compact,scan],"flash-compact-scan-check",2),
            ([compact,scan,check.replace("J=16","J=32")],"flash-compact-scan-check",2),
            ([compact,scan,check],"flash-compact-scan",2),
            ([compact.replace("type=12","type=259")],"flash-compact-moe",2),
            ([compact.replace("K=2560","K=640")],"flash-compact-moe",2),
            ([compact,scan.replace("slots=592","slots=1")],"flash-compact-scan",2),
            ([compact,scan,check,"Q4R_MOE_DESCRIPTOR_SCAN_CHECK mismatch experts=512 J=16"],"flash-compact-scan-check",2)):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(lines),"off",phase,expected_family=family)
        q8="Q4R_Q8_COMPACT_MOE J=16 tokens=128 K=2048 M=512 experts=256 picks=8 rect_blocks=2048 compact_blocks=512"
        qscan="Q4R_MOE_DESCRIPTOR_SCAN active=1 experts=256 J=16 slots=320"
        qcheck="Q4R_MOE_DESCRIPTOR_SCAN_CHECK pass=1 experts=256 J=16"
        require_feature_evidence(summarize([q8,qscan,qcheck]),"off","q8-compact-scan-check")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([q8,qscan]),"off","q8-compact-scan-check")
        auto="Q4R_PERF_AUTO schema=1 family=2 master=-1 requested=4294901887 added=4294901887 effective=4294901887 explicit=0 mtp=0 dflash=0"
        default="Q4R_MOE_DEFAULTS schema=1 family=2 compact=1 scan=1"
        require_feature_evidence(summarize([auto,default,compact,scan]),"off","auto-profile-moe",expected_family=2)
        require_feature_evidence(summarize([auto,default,compact,scan,check]),"off","auto-profile-moe-check",expected_family=2)
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([auto,default.replace("scan=1","scan=0"),compact,scan]),"off","auto-profile-moe",expected_family=2)

    def test_test11_profile_requires_exact_new_defaults_and_dispatch(self):
        for family,mask,compact in ((1,4294903807,0),(2,4294901887,1)):
            auto=f"Q4R_PERF_AUTO schema=1 family={family} master=1 requested={mask} added={mask} effective={mask} explicit=0 mtp=0 dflash=0"
            default=f"Q4R_MOE_DEFAULTS schema=1 family={family} compact={compact} scan=1"
            ple="Q4R_PLE_SMALL active=1 kind=direct rows=16 row_bytes=90"
            score="Q4R_QSA_WAVE32_DECODE active=1 blocks=6250 queries=1 waves_per_block=8"
            check="Q4R_QSA_WAVE32_DECODE_CHECK pass=1"
            require_feature_evidence(summarize([auto,default,ple]),"off","auto-profile-moe",expected_family=family)
            require_feature_evidence(summarize([auto,default,score,check]),"off","auto-profile-moe-check",expected_family=family)
            for lines,phase in (([auto,ple],"auto-profile-moe"),([auto,default],"auto-profile-moe"),
                ([auto,default,default,ple],"auto-profile-moe"),
                ([auto,default,default+" private/path",ple],"auto-profile-moe"),
                ([auto,default.replace("scan=1","scan=0"),ple],"auto-profile-moe"),
                ([auto,default,ple],"auto-profile"),
                ([auto,score,check],"auto-profile-moe-check"),
                ([auto,default,score,check],"auto-profile-moe")):
                with self.subTest(family=family,phase=phase),self.assertRaises(ValueError):
                    require_feature_evidence(summarize(lines),"off",phase,expected_family=family)

    def test_auto_profile_actual_defaults_and_execution(self):
        q8="Q4R_PERF_AUTO schema=1 family=1 master=1 requested=4294903807 added=4294903807 effective=4294903807 explicit=0 mtp=0 dflash=0"
        flash="Q4R_PERF_AUTO schema=1 family=2 master=-1 requested=4294901887 added=4294901887 effective=4294901887 explicit=0 mtp=0 dflash=0"
        ple="Q4R_PLE_SMALL active=1 kind=direct rows=16 row_bytes=90"
        narrow="Q4R_Q8_REUSE_NARROW active=1 tokens=2 capacity=2 fused=0 shared=0"
        for marker,family in ((q8,1),(flash,2)):
            require_feature_evidence(summarize([marker,ple]),"off","auto-profile",expected_family=family)
        for marker,family in ((q8,2),(flash,1)):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize([marker,ple]),"off","auto-profile",expected_family=family)
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([flash,ple,narrow]),"off","auto-profile",expected_family=2)
        require_feature_evidence(summarize([q8,narrow,ple]),"fixed4","auto-profile")
        for lines,mode,phase in (([q8],"off","auto-profile"),([ple],"off","auto-profile"),
            ([q8,q8,ple],"off","auto-profile"),([flash,ple],"fixed4","auto-profile"),
            ([flash.replace("effective=4294901887","effective=4294901886"),ple],"off","auto-profile"),
            ([flash.replace("requested=4294901887","requested=4294903807"),ple],"off","auto-profile"),
            ([q8,ple],"off","ple-small-direct"),
            ([q8,ple,"Q4R_QSA_WAVE32_DECODE_CHECK pass=1"],"off","auto-profile")):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(lines),mode,phase)
        score="Q4R_QSA_WAVE32_DECODE active=1 blocks=6250 queries=1 waves_per_block=8"
        score_check="Q4R_QSA_WAVE32_DECODE_CHECK pass=1"
        reuse="Q4R_Q8_EXPERT_REUSE active=1 tokens=2 K=2048 M=512 experts=256 picks=8 fused=0 shared=0"
        reuse_check="Q4R_Q8_EXPERT_REUSE_CHECK pass=1 fused=0 shared=0"
        narrow_check="Q4R_Q8_REUSE_NARROW_CHECK pass=1 capacity=2 fused=0 shared=0"
        good=[q8,ple,score,score_check,reuse,reuse_check,narrow,narrow_check]
        require_feature_evidence(summarize(good),"fixed4","auto-profile-check")
        require_feature_evidence(summarize([flash,ple,score,score_check]),"off","auto-profile-check",expected_family=2)
        for i in (0,2,3,4,5,6,7):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(good[:i]+good[i+1:]),"fixed4","auto-profile-check")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize([q8,ple]),"off","auto-profile-check")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(good),"fixed4","auto-profile")
        off="Q4R_PERF_AUTO schema=1 family=0 master=0 requested=0 added=0 effective=0 explicit=0 mtp=0 dflash=0"
        require_feature_evidence(summarize([off]),"off","baseline")

    def test_ple_small_actual_activation(self):
        direct="Q4R_PLE_SMALL active=1 kind=direct rows=16 row_bytes=90"
        scratch="Q4R_PLE_SMALL active=1 kind=scratch rows=32 row_bytes=96"
        require_feature_evidence(summarize([direct]),"off","ple-small-direct")
        require_feature_evidence(summarize([scratch]),"off","ple-gather-scratch")
        require_feature_evidence(summarize([direct,scratch]),"off","ple-small-combined")
        for lines,phase in (([],"ple-small-direct"),([direct],"ple-small-combined"),
                            ([direct,scratch],"ple-small-direct"),([scratch],"baseline"),
                            ([direct.replace("rows=16","rows=64")],"ple-small-direct"),
                            ([scratch.replace("row_bytes=96","row_bytes=4097")],"ple-gather-scratch")):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(lines),"off",phase)
        all_markers=[direct,scratch,"Q4R_PLE_IO_POOL active=1 reused=1 slots=16 rows=32",
                     "Q4R_PLE_TAIL reused=1 rows=1024 row_bytes=80",
                     "Q4R_PLE_HASH_PREFIX active=1 stage=prefetch tokens=8192 heads=16",
                     "Q4R_PLE_HASH_PREFIX active=1 stage=input tokens=1 heads=16"]
        require_feature_evidence(summarize(all_markers),"off","ple-all")
        for i in range(len(all_markers)):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(all_markers[:i]+all_markers[i+1:]),"off","ple-all")

    def test_ple_actual_activation(self):
        io = "Q4R_PLE_IO_POOL active=1 reused=1 slots=16 rows=32"
        tail = "Q4R_PLE_TAIL reused=1 rows=1024 row_bytes=80"
        hp = "Q4R_PLE_HASH_PREFIX active=1 stage=prefetch tokens=8192 heads=16"
        hi = "Q4R_PLE_HASH_PREFIX active=1 stage=input tokens=1 heads=16"
        good = [io,tail,hp,hi]
        require_feature_evidence(summarize(good),"off","ple-combined")
        for i in range(len(good)):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(good[:i]+good[i+1:]),"off","ple-combined")
        for phase, lines in (("ple-io-pool",[io]),("ple-tail",[tail]),("ple-hash-prefix",[hp,hi])):
            require_feature_evidence(summarize(lines),"fixed4",phase)
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(good),"fixed4",phase)
        for bad in (io.replace("slots=16","slots=15"),io.replace("rows=32","rows=64"),
                    tail.replace("row_bytes=80","row_bytes=81"),hp.replace("heads=16","heads=129"),
                    hi+" private/path"):
            self.assertEqual(summarize([bad])["ignored_markers"],1)

    def test_missing_and_bounded(self):
        self.assertFalse(summarize(["unrelated"])["adaptive_observed"])
        reset = "Q4R_ADAPT reset ctx=100 band=0 sampled=0"
        self.assertEqual(len(summarize([reset] * 1000)["recent_adaptive"]), 128)


if __name__ == "__main__":
    unittest.main()
