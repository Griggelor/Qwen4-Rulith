"""Run a controlled, local Q8 diagnostic matrix with a dedicated llama-server.

Requires Python 3.11+. No download, installation or modification of existing binaries.
Only runs the explicitly supplied executable and terminates its own child process.
"""
import argparse
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from direct_bench import NoRedirect, SAMPLING_PROFILES, sampling_settings, suffix_identity
from model_preflight import preflight
from runtime_identity import verify_runtime,resolve_server,validate_record
from log_input import summarize_file,require_clean_ingestion
from support_report import summarize, require_feature_evidence, AUTO_PROFILE_PHASES, AUTO_MOE_PHASES, TEST12_PHASES, TEST13_PHASES, TEST14_PHASES, TEST15_PHASES, TOPK_PHASES, COMPACT_TILE_PHASES
from benchmark_modes import MODES, DFLASH_MODES, DFLASH_SPLIT, DUAL_MODE, TIMED_MODES, draft_limit, verify_limit, validate_sampling_mode

ENGINE_FILES = ("llama-server.exe", "llama-server-impl.dll", "llama-common.dll",
                "llama.dll", "mtmd.dll", "ggml.dll", "ggml-base.dll",
                "ggml-cpu.dll", "ggml-hip.dll")
# Values from pinned Rulith manager.py lines 38–78, 890–897, 1728–1789.
# Configuration facts, not a dependency on the desktop manager.
PROFILE_ID = "rulith-v0.9.0-qwen4-q8-diagnostic-v6"
MATRIX_SCHEMA = 6
RULITH_HIP_GATES = {
    "LLAMA_MMB": "1", "LLAMA_MMB_MIN_T": "512", "LLAMA_MMB_BF16W": "1",
    "LLAMA_MMB_GLU": "1", "LLAMA_MMB_TALL": "2", "LLAMA_MMB_CACHE": "4",
    "LLAMA_MMB_F32SPLIT": "2", "LLAMA_MMB_HC16": "0", "LLAMA_MMB_SHADOW": "2",
    "LLAMA_MMB_DOWN16": "1", "LLAMA_HC_CN_SHAPE": "1", "LLAMA_HC_GATEMIX": "1",
    "LLAMA_HC_MIX_FUSE": "1", "LLAMA_HC_BLK16": "1", "LLAMA_HC_RES16": "1",
    "LLAMA_HC_PACK_DI": "1", "LLAMA_NORM_GATED": "1", "LLAMA_NORM_ROWS": "1",
    "LLAMA_IDX_RELU_SUM": "1", "LLAMA_PLE_CONV": "1", "LLAMA_GDN_CONV": "1",
    "STRIX_SPEC_DRAFT_UBATCH": "2048", "LLAMA_MTP_INDEX_SHARE": "1", "LLAMA_MTP_QSA": "1",
}
RULITH_QSA_GATES = {
    "LLAMA_QSA_SPARSE": "1", "LLAMA_QSA_BLOCK_SELECTION": "1",
    "LLAMA_QSA_COMPACT_METADATA": "1", "LLAMA_QSA_DENSE_SHORTCUT": "1",
    "LLAMA_QSA_DIRECT_INDICES": "1", "LLAMA_QSA_FA_V3": "1",
    "LLAMA_QSA_FUSE_EXPAND": "1", "LLAMA_QSA_NO_DENSE_MASK": "1",
    "LLAMA_QSA_PACK_KEYS": "1", "LLAMA_QSA_PACK_VALUES": "1",
    "LLAMA_QSA_SCORE_BOUNDS": "1", "LLAMA_QSA_WHOLE_ATTN": "1",
    "LLAMA_QSA_DECODE_GATHER": "1", "LLAMA_QSA_BLOCK_KEY_CACHE": "1",
}
PHASES = {
    "baseline": {},
    "topk-tie-scan": {"Q4R_TOPK_TIE_SCAN":"1"},
    "topk-tie-scan-check": {"Q4R_TOPK_TIE_SCAN":"1","Q4R_TOPK_TIE_SCAN_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "auto-profile": {"Q4R_PERF_AUTO":"1"},
    "auto-profile-lowbit": {"Q4R_PERF_AUTO":"1","Q4R_RUNTIME_LOG":"1"},
    "auto-profile-lowbit-check": {"Q4R_PERF_AUTO":"1","Q4R_RUNTIME_LOG":"1","Q4R_Q8_EXPERT_REUSE_CHECK":"1",
                                "Q4R_QSA_DIRECT_PREFILL_CHECK":"1","Q4R_QSA_WAVE32_DECODE_CHECK":"1",
                                "Q4R_MOE_DESCRIPTOR_SCAN_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "flash-lowbit-reuse": {"Q4R_FLASH_LOWBIT_REUSE":"1"},
    "flash-lowbit-reuse-check": {"Q4R_FLASH_LOWBIT_REUSE":"1","Q4R_Q8_EXPERT_REUSE_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "auto-profile-integer": {"Q4R_PERF_AUTO":"1","Q4R_RUNTIME_LOG":"1"},
    "auto-profile-integer-check": {"Q4R_PERF_AUTO":"1","Q4R_RUNTIME_LOG":"1","Q4R_Q8_EXPERT_REUSE_CHECK":"1",
                                "Q4R_QSA_DIRECT_PREFILL_CHECK":"1","Q4R_QSA_WAVE32_DECODE_CHECK":"1",
                                "Q4R_MOE_DESCRIPTOR_SCAN_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "qsa-dpp-decode": {"Q4R_QSA_WAVE32_DECODE":"1","Q4R_QSA_DPP":"1"},
    "qsa-dpp-decode-check": {"Q4R_QSA_WAVE32_DECODE":"1","Q4R_QSA_DPP":"1","Q4R_QSA_WAVE32_DECODE_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "qsa-pair-dpp": {"Q4R_QSA_WAVE32_DECODE":"1","Q4R_QSA_PAIR_DECODE":"1","Q4R_QSA_DPP":"1"},
    "qsa-pair-dpp-check": {"Q4R_QSA_WAVE32_DECODE":"1","Q4R_QSA_PAIR_DECODE":"1","Q4R_QSA_DPP":"1","Q4R_QSA_WAVE32_DECODE_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "flash-q8-reuse": {"Q4R_FLASH_Q8_REUSE":"1"},
    "flash-q8-reuse-check": {"Q4R_FLASH_Q8_REUSE":"1","Q4R_Q8_EXPERT_REUSE_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "auto-profile-pair": {"Q4R_PERF_AUTO":"1","Q4R_RUNTIME_LOG":"1"},
    "auto-profile-pair-check": {"Q4R_PERF_AUTO":"1","Q4R_RUNTIME_LOG":"1","Q4R_Q8_EXPERT_REUSE_CHECK":"1",
                                "Q4R_QSA_DIRECT_PREFILL_CHECK":"1","Q4R_QSA_WAVE32_DECODE_CHECK":"1",
                                "Q4R_MOE_DESCRIPTOR_SCAN_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "qsa-pair-decode": {"Q4R_QSA_WAVE32_DECODE":"1","Q4R_QSA_PAIR_DECODE":"1"},
    "qsa-pair-decode-check": {"Q4R_QSA_WAVE32_DECODE":"1","Q4R_QSA_PAIR_DECODE":"1","Q4R_QSA_WAVE32_DECODE_CHECK":"1",
                              "GGML_CUDA_DISABLE_GRAPHS":"1"},
    "auto-profile-runtime": {"Q4R_PERF_AUTO":"1","Q4R_RUNTIME_LOG":"1"},
    "auto-profile-runtime-check": {"Q4R_PERF_AUTO":"1","Q4R_RUNTIME_LOG":"1","Q4R_Q8_EXPERT_REUSE_CHECK":"1",
                                   "Q4R_QSA_DIRECT_PREFILL_CHECK":"1","Q4R_QSA_WAVE32_DECODE_CHECK":"1",
                                   "Q4R_MOE_DESCRIPTOR_SCAN_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "sampler-clone-skip": {"Q4R_SKIP_SAMPLER_CLONE":"1","Q4R_RUNTIME_LOG":"1"},
    "q8-compact-tail": {"Q4R_Q8_COMPACT_MOE":"1","Q4R_MOE_DESCRIPTOR_SCAN":"1","Q4R_MOE_TAIL_INIT":"1","Q4R_RUNTIME_LOG":"1"},
    "q8-compact-tail-check": {"Q4R_Q8_COMPACT_MOE":"1","Q4R_MOE_DESCRIPTOR_SCAN":"1","Q4R_MOE_TAIL_INIT":"1",
                              "Q4R_RUNTIME_LOG":"1","Q4R_MOE_DESCRIPTOR_SCAN_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "flash-compact-tail": {"Q4R_FLASH_COMPACT_MOE":"1","Q4R_MOE_DESCRIPTOR_SCAN":"1","Q4R_MOE_TAIL_INIT":"1","Q4R_RUNTIME_LOG":"1"},
    "flash-compact-tail-check": {"Q4R_FLASH_COMPACT_MOE":"1","Q4R_MOE_DESCRIPTOR_SCAN":"1","Q4R_MOE_TAIL_INIT":"1",
                                 "Q4R_RUNTIME_LOG":"1","Q4R_MOE_DESCRIPTOR_SCAN_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "auto-profile-moe": {"Q4R_PERF_AUTO":"1"},
    "auto-profile-moe-check": {"Q4R_PERF_AUTO":"1","Q4R_Q8_EXPERT_REUSE_CHECK":"1",
                               "Q4R_QSA_DIRECT_PREFILL_CHECK":"1","Q4R_QSA_WAVE32_DECODE_CHECK":"1",
                               "Q4R_MOE_DESCRIPTOR_SCAN_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "auto-profile-check": {"Q4R_PERF_AUTO":"1","Q4R_Q8_EXPERT_REUSE_CHECK":"1",
                           "Q4R_QSA_DIRECT_PREFILL_CHECK":"1","Q4R_QSA_WAVE32_DECODE_CHECK":"1",
                           "Q4R_MOE_DESCRIPTOR_SCAN_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "flash-compact-moe": {"Q4R_FLASH_COMPACT_MOE":"1"},
    "flash-compact-scan": {"Q4R_FLASH_COMPACT_MOE":"1","Q4R_MOE_DESCRIPTOR_SCAN":"1"},
    "flash-compact-scan-check": {"Q4R_FLASH_COMPACT_MOE":"1","Q4R_MOE_DESCRIPTOR_SCAN":"1",
                                  "Q4R_MOE_DESCRIPTOR_SCAN_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "q8-compact-scan": {"Q4R_Q8_COMPACT_MOE":"1","Q4R_MOE_DESCRIPTOR_SCAN":"1"},
    "q8-compact-scan-check": {"Q4R_Q8_COMPACT_MOE":"1","Q4R_MOE_DESCRIPTOR_SCAN":"1",
                               "Q4R_MOE_DESCRIPTOR_SCAN_CHECK":"1","GGML_CUDA_DISABLE_GRAPHS":"1"},
    "q8-compact-moe": {"Q4R_Q8_COMPACT_MOE": "1"},
    "q8-expert-reuse": {"Q4R_Q8_EXPERT_REUSE": "1"},
    "q8-expert-fused": {"Q4R_Q8_EXPERT_REUSE": "1", "Q4R_Q8_EXPERT_REUSE_FUSED": "1"},
    "q8-expert-narrow": {"Q4R_Q8_EXPERT_REUSE": "1", "Q4R_Q8_REUSE_NARROW": "1"},
    "q8-expert-narrow-fused": {"Q4R_Q8_EXPERT_REUSE": "1", "Q4R_Q8_EXPERT_REUSE_FUSED": "1", "Q4R_Q8_REUSE_NARROW": "1"},
    "q8-expert-narrow-check": {"Q4R_Q8_EXPERT_REUSE": "1", "Q4R_Q8_REUSE_NARROW": "1",
                              "Q4R_Q8_EXPERT_REUSE_CHECK": "1", "GGML_CUDA_DISABLE_GRAPHS": "1"},
    "q8-expert-narrow-fused-check": {"Q4R_Q8_EXPERT_REUSE": "1", "Q4R_Q8_EXPERT_REUSE_FUSED": "1",
                                    "Q4R_Q8_REUSE_NARROW": "1", "Q4R_Q8_EXPERT_REUSE_CHECK": "1",
                                    "GGML_CUDA_DISABLE_GRAPHS": "1"},
    "qsa-direct-prefill": {"Q4R_QSA_DIRECT_PREFILL": "1"},
    "qsa-wave32-decode": {"Q4R_QSA_WAVE32_DECODE": "1"},
    "qsa-wave32-decode-check": {"Q4R_QSA_WAVE32_DECODE": "1", "Q4R_QSA_WAVE32_DECODE_CHECK": "1",
                                "GGML_CUDA_DISABLE_GRAPHS": "1"},
    "ple-io-pool": {"Q4R_PLE_IO_POOL": "1"},
    "ple-tail": {"Q4R_PLE_KEEP_TAIL": "1"},
    "ple-hash-prefix": {"Q4R_PLE_HASH_PREFIX": "1"},
    "ple-combined": {"Q4R_PLE_IO_POOL": "1", "Q4R_PLE_KEEP_TAIL": "1", "Q4R_PLE_HASH_PREFIX": "1"},
    "ple-small-direct": {"Q4R_PLE_DIRECT_SINGLE":"1"},
    "ple-gather-scratch": {"Q4R_PLE_GATHER_SCRATCH":"1"},
    "ple-small-combined": {"Q4R_PLE_DIRECT_SINGLE":"1","Q4R_PLE_GATHER_SCRATCH":"1"},
    "ple-all": {"Q4R_PLE_IO_POOL":"1","Q4R_PLE_KEEP_TAIL":"1","Q4R_PLE_HASH_PREFIX":"1",
                "Q4R_PLE_DIRECT_SINGLE":"1","Q4R_PLE_GATHER_SCRATCH":"1"},
    "q8-expert-reuse-check": {"Q4R_Q8_EXPERT_REUSE": "1", "Q4R_Q8_EXPERT_REUSE_CHECK": "1",
                              "GGML_CUDA_DISABLE_GRAPHS": "1"},
    "q8-expert-fused-check": {"Q4R_Q8_EXPERT_REUSE": "1", "Q4R_Q8_EXPERT_REUSE_FUSED": "1",
                              "Q4R_Q8_EXPERT_REUSE_CHECK": "1", "GGML_CUDA_DISABLE_GRAPHS": "1"},
    "qsa-direct-prefill-check": {"Q4R_QSA_DIRECT_PREFILL": "1", "Q4R_QSA_DIRECT_PREFILL_CHECK": "1",
                                 "GGML_CUDA_DISABLE_GRAPHS": "1"},
    "no-gather": {"LLAMA_QSA_DECODE_GATHER": "0"},
    "dflash-no-anchor": {"Q4R_DFLASH_SKIP_ANCHOR": "1"},
    "dflash-feature-batch": {"Q4R_DFLASH_FEATURE_BATCH": "1"},
    "dual-swa-trim": {"Q4R_DFLASH_SWA_TRIM": "1"},
    "dual-ring-prefill": {"Q4R_DFLASH_RING_PREFILL": "1"},
    "dual-combined": {"Q4R_DFLASH_SWA_TRIM": "1", "Q4R_DFLASH_RING_PREFILL": "1",
                      "Q4R_DFLASH_SHORT_BLOCK": "1", "Q4R_DFLASH_SKIP_ANCHOR": "1",
                      "Q4R_DFLASH_FEATURE_BATCH": "1"},
    "dflash-short-block": {"Q4R_DFLASH_SHORT_BLOCK": "1"},
    "dflash-combined": {"Q4R_DFLASH_SHORT_BLOCK": "1", "Q4R_DFLASH_SKIP_ANCHOR": "1"},
    "qsa-no-block-cache": {"LLAMA_QSA_BLOCK_KEY_CACHE": "0"},
    "qsa-no-fused-gather": {"STRIX_FA_GATHER": "0"},
    "qsa-strip256": {"LLAMA_QSA_QUERY_STRIP": "256"},
    "qsa-strip1024": {"LLAMA_QSA_QUERY_STRIP": "1024"},
    "mtp-share-refresh16": {"LLAMA_MTP_INDEX_SHARE_REFRESH": "16"},
    "mtp-share-refresh64": {"LLAMA_MTP_INDEX_SHARE_REFRESH": "64"},
    "mtp-share-refresh128": {"LLAMA_MTP_INDEX_SHARE_REFRESH": "128"},
    "mtp-share-min16k": {"LLAMA_MTP_INDEX_SHARE_MIN_KV": "16384"},
    "mtp-scoped-profile": {"Q4R_QSA_PROFILE": "1"},
    "gdn-no-lazy": {"STRIX_GDN_LAZY": "0"},
    "gdn-acc16": {"STRIX_GDN_ACC": "16"},
    "gdn-acc24": {"STRIX_GDN_ACC": "24"},
    "no-mtp-qsa": {"LLAMA_MTP_QSA": "0", "LLAMA_MTP_INDEX_SHARE": "0"},
    "no-indexshare": {"LLAMA_MTP_INDEX_SHARE": "0"},
    "mtp-no-history-copy": {"Q4R_MTP_NO_HISTORY_COPY": "1"},
    "mtp-min1-no-share": {"LLAMA_MTP_INDEX_SHARE": "0", "LLAMA_MTP_QSA_MIN_T": "1"},
}
for _phase in COMPACT_TILE_PHASES:
    _prefix, _, _width = _phase.split("-")
    PHASES[_phase] = {"Q4R_FLASH_COMPACT_MOE" if _prefix=="flash" else "Q4R_Q8_COMPACT_MOE":"1",
                      "FORK_COMPACT_J":_width[1:]}
STRIP_PREFIXES = ("LLAMA_", "GGML_", "STRIX_", "Q4R_", "FORK_")
KERNEL_CHECK_PHASES = ("q8-expert-reuse-check", "q8-expert-fused-check", "qsa-direct-prefill-check", "qsa-wave32-decode-check",
                       "q8-expert-narrow-check", "q8-expert-narrow-fused-check", "auto-profile-check", "auto-profile-moe-check",
                       "flash-compact-scan-check","q8-compact-scan-check","auto-profile-runtime-check","q8-compact-tail-check","flash-compact-tail-check","auto-profile-pair-check","qsa-pair-decode-check",
                       "auto-profile-integer-check","qsa-dpp-decode-check","qsa-pair-dpp-check","flash-q8-reuse-check","auto-profile-lowbit-check","flash-lowbit-reuse-check","topk-tie-scan-check")
KERNEL_PHASES = ("q8-compact-moe", "q8-expert-reuse", "q8-expert-fused", "qsa-direct-prefill", "qsa-wave32-decode",
                 "q8-expert-narrow", "q8-expert-narrow-fused", "q8-compact-scan",
                 "flash-compact-moe","flash-compact-scan") + KERNEL_CHECK_PHASES
PLE_PHASES = ("ple-io-pool", "ple-tail", "ple-hash-prefix", "ple-combined",
              "ple-small-direct","ple-gather-scratch","ple-small-combined","ple-all")
NATIVE_EVIDENCE_PHASES = KERNEL_PHASES + PLE_PHASES + ("auto-profile","auto-profile-moe") + TEST12_PHASES + TEST13_PHASES + TEST14_PHASES + TEST15_PHASES + TOPK_PHASES + COMPACT_TILE_PHASES
GENERAL_PHASES = NATIVE_EVIDENCE_PHASES + ("baseline", "no-gather", "gdn-no-lazy", "gdn-acc16", "gdn-acc24",
                  "qsa-no-block-cache", "qsa-no-fused-gather", "qsa-strip256", "qsa-strip1024")
DFLASH_PHASES = ("dflash-no-anchor", "dflash-short-block", "dflash-combined", "dflash-feature-batch")
DUAL_PHASES = ("dual-swa-trim", "dual-ring-prefill", "dual-combined")


def validate_cell(phase, mode, sampling):
    validate_sampling_mode(mode, sampling)
    if phase in COMPACT_TILE_PHASES and mode!="off":
        raise ValueError("compact tile sweep requires AR prefill without a drafter")
    if phase=="sampler-clone-skip" and mode in ("off",DUAL_MODE):
        raise ValueError("sampler clone experiment requires a pure speculative verifier")
    if (phase.startswith("auto-profile-runtime") or phase in TEST13_PHASES + TEST14_PHASES + TEST15_PHASES + TOPK_PHASES) and mode==DUAL_MODE:
        raise ValueError("use dedicated dual experiment")
    if phase.startswith(("flash-compact-","flash-q8-reuse","flash-lowbit-reuse")):
        raise ValueError("use the dedicated Flash-Next client for Flash-Next compact MMQ")
    if phase in KERNEL_CHECK_PHASES and sampling != "greedy":
        raise ValueError("kernel parity diagnostics require greedy sampling")
    if phase.startswith("q8-expert-") and mode == "off":
        raise ValueError("short-batch expert reuse requires speculative verification")
    if mode == DUAL_MODE:
        if phase not in GENERAL_PHASES and phase not in DUAL_PHASES:
            raise ValueError("use a general or explicit dual experiment phase")
        return
    if phase in DUAL_PHASES:
        raise ValueError("dual experiment requires dualadaptive")
    if phase in DFLASH_PHASES:
        if mode not in DFLASH_MODES:
            raise ValueError("DFlash2 experiment requires DFlash2 modes only")
        if phase in ("dflash-short-block", "dflash-combined"):
            if sampling != "greedy" or (mode not in DFLASH_SPLIT and mode != "dflashadaptive"):
                raise ValueError("short block requires greedy reduced-verification or adaptive mode")
    elif phase not in GENERAL_PHASES and (mode == "off" or mode in DFLASH_MODES):
        raise ValueError("MTP-specific experiment requires MTP-on modes only")

SHA_RE = re.compile(r"[0-9a-f]{64}")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def gguf_shards(first):
    """Require the first shard and every declared sibling. No download."""
    first = first.resolve(strict=True)
    if not first.is_file() or first.suffix.lower() != ".gguf":
        raise ValueError("expected local GGUF")
    m = re.fullmatch(r"(.+)-(\d{5})-of-(\d{5})\.gguf", first.name)
    if not m:
        return [first]
    prefix, index, total = m.groups()
    if int(index) != 1 or not 1 <= int(total) <= 1000:
        raise ValueError("select first GGUF shard")
    paths = [first.with_name(f"{prefix}-{i:05d}-of-{total}.gguf")
             for i in range(1, int(total) + 1)]
    if not all(p.is_file() for p in paths):
        raise ValueError("GGUF shard missing")
    return paths


def identity(paths):
    # Ordered content-only identity, not local names or paths.
    entries = [{"bytes": p.stat().st_size, "sha256": sha(p)} for p in paths]
    digest = hashlib.sha256(json.dumps(entries, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return digest, entries


def child_env(parent, phase, mode, profile=False):
    env = {k: v for k, v in parent.items()
           if not k.upper().startswith(STRIP_PREFIXES)}
    controls = dict(RULITH_HIP_GATES, **RULITH_QSA_GATES)
    controls.update(LLAMA_QSA_QUERY_STRIP="512", LLAMA_TRUNK_DECODE_Q6K="0",
                    LLAMA_MTP_QSA_MIN_T="128", STRIX_SPEC_ADAPT="0",
                    Q4R_SINGLE_ADAPT="0", Q4R_MTP_NO_HISTORY_COPY="0", Q4R_PERF_AUTO="0")
    controls.update(PHASES[phase])
    if phase == "mtp-scoped-profile":
        # Test model-scope resolution rather than forcing the equivalent gates.
        controls.pop("LLAMA_MTP_QSA",None)
        controls.pop("LLAMA_MTP_INDEX_SHARE",None)
    if mode in DFLASH_MODES:
        controls = {k: v for k, v in controls.items() if not k.startswith("LLAMA_MTP_")}
    if mode == "off":
        controls = {k: v for k, v in controls.items()
                    if not k.startswith("LLAMA_MTP_") and k != "STRIX_SPEC_DRAFT_UBATCH"}
    elif mode == "adaptive":
        controls.update(STRIX_SPEC_ADAPT="1", Q4R_SINGLE_ADAPT="1",
                        STRIX_SPEC_DRAFT_CAP="4", STRIX_SPEC_DRAFT_BY_SLOTS="2",
                        STRIX_SPEC_DRAFT_BY_SLOTS_SAMPLED="2")
    elif mode == DUAL_MODE:
        controls.update(Q4R_DMTP_EXPERIMENT="1", STRIX_SPEC_DRAFT_CAP="7",
                        STRIX_SPEC_DRAFT_BY_SLOTS="7", STRIX_SPEC_DRAFT_BY_SLOTS_SAMPLED="7")
    elif mode == "dflashadaptive":
        controls.update(STRIX_SPEC_ADAPT="1", Q4R_DFLASH_ADAPT="1",
                        STRIX_SPEC_DRAFT_CAP="7", STRIX_SPEC_DRAFT_BY_SLOTS="3",
                        STRIX_SPEC_DRAFT_BY_SLOTS_SAMPLED="3")
    else:
        cap = verify_limit(mode)
        controls["STRIX_SPEC_DRAFT_CAP"] = cap
        controls["STRIX_SPEC_DRAFT_BY_SLOTS"] = cap
        controls["STRIX_SPEC_DRAFT_BY_SLOTS_SAMPLED"] = cap
    if phase in AUTO_PROFILE_PHASES:
        # Native model detection supplies these defaults; fixed-width and
        # sampled/adaptive policy remains explicitly controlled by mode.
        controls.pop("Q4R_MTP_NO_HISTORY_COPY",None)
        if mode not in DFLASH_MODES and mode not in ("off",DUAL_MODE):
            controls.pop("LLAMA_MTP_QSA",None)
            controls.pop("LLAMA_MTP_INDEX_SHARE",None)
    if profile:
        controls.update(STRIX_GPU_TIMELINE="16", STRIX_GPU_TIMELINE_PRINT="8",
                        STRIX_GPU_TIMELINE_ROWS="64", STRIX_GPU_TIMELINE_CHAINS="1",
                        STRIX_GPU_TIMELINE_NAMES="1", Q4R_TRACE_GRAPH="1",
                        Q4R_TRACE_BACKEND="1", STRIX_SPEC_TIMING="1",
                        STRIX_SPEC_ADAPT_DEBUG="1")
    env.update(controls)
    return env, controls


def bind_private_sidecar(env, mode, dflash_head):
    """Only subprocess env gets the resolved path; never serialize it in controls."""
    if mode == DUAL_MODE:
        if not dflash_head:
            raise ValueError("explicit local DFlash2 sidecar required for dual mode")
        env["Q4R_DMTP_DFLASH_MODEL"] = str(dflash_head)
    return env


def mtp_source(args):
    # Existing CLI keeps its sidecar default; embedded is explicit, never a fallback.
    return "embedded" if getattr(args, "mtp_source", "sidecar") == "embedded" else "sidecar" if args.head is not None else "off"


EMBEDDED_AUTO_PHASES=("auto-profile-lowbit","auto-profile-lowbit-check")
EMBEDDED_PHASES=("baseline",)+EMBEDDED_AUTO_PHASES


def validate_embedded_runtime(source,phase,runtime):
    """Only Test18 declared portable identity has the reviewed native fix.

    This is content/manifest identity, not authentication or GPU activation.
    The existing strict automatic feature validator still runs after execution.
    """
    if source=="embedded" and phase in EMBEDDED_AUTO_PHASES:
        record=validate_record(runtime)
        if record is None or record["test_id"]!="Test18":
            raise ValueError("embedded automatic profile requires complete Test18 runtime identity")


def validate_mtp_source(args):
    source = mtp_source(args)
    needs_mtp = any(m != "off" and m not in DFLASH_MODES for m in args.modes)
    if source == "embedded":
        if args.head is not None or args.dflash_head is not None:
            raise ValueError("embedded MTP must not supply a sidecar")
        if args.phase not in EMBEDDED_PHASES or any(m != "off" and not m.startswith("fixed") for m in args.modes):
            raise ValueError("embedded MTP requires baseline or Test18 automatic profile and fixed-width modes")
    elif needs_mtp and source != "sidecar":
        raise ValueError("explicit compatible local MTP sidecar required, or --mtp-source embedded")
    return source


def proposer_source(mode, source):
    if mode == "off":
        return "off"
    if mode in DFLASH_MODES:
        return "dflash"
    if mode == DUAL_MODE:
        return "dual_sidecar"
    if source not in ("embedded", "sidecar"):
        raise ValueError("active MTP source required")
    return source


def command(args, mode):
    cmd = [str(args.server), "--model", str(args.model), "--host", "127.0.0.1",
           "--port", str(args.port), "--ctx-size", "262144", "--parallel", "1",
           "--n-gpu-layers", "999", "--flash-attn", "on", "--cache-type-k", "q8_0",
           "--cache-type-v", "q8_0", "--load-mode", "none", "--lazy-mode", "on-direct",
           "--batch-size", str(args.batch), "--ubatch-size", str(args.ubatch),
           "--threads", "16", "--poll", "0", "--fit", "off",
           "--cache-prompt", "--cache-ram", "1024", "--no-cache-idle-slots",
           "--ctx-checkpoints", "8", "--checkpoint-min-step", "4096",
           "--no-context-shift", "--no-webui"]
    if mtp_source(args)=="embedded" and getattr(args,"phase","baseline") in EMBEDDED_AUTO_PHASES:
        cmd += ["--no-mmproj"]
    if mode == "off":
        return cmd + ["--spec-type", "none"]
    if mode == DUAL_MODE:
        cmd += ["--temp", "0", "--no-mmproj"]
    kind = "draft-dflash" if mode in DFLASH_MODES else "draft-mtp"
    source = proposer_source(mode, mtp_source(args))
    if source == "embedded" and args.head is not None:
        raise ValueError("embedded MTP must not supply a sidecar")
    head = args.dflash_head if mode in DFLASH_MODES else args.head
    if source != "embedded" and head is None:
        raise ValueError("explicit drafter path required")
    cmd += ["--spec-type", kind]
    if source != "embedded":
        cmd += ["--spec-draft-model", str(head)]
    return cmd + [
                  "--spec-draft-n-max", draft_limit(mode), "--spec-draft-n-min", "0", "--spec-draft-p-min", "0",
                  "--spec-draft-ngl", "999", "--spec-draft-type-k", "f16", "--spec-draft-type-v", "f16"]


def port_free(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if sys.platform == "win32":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind(("127.0.0.1", port))


def wait_ready(proc, url, timeout):
    deadline = time.monotonic() + timeout
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError("dedicated server exited before ready; inspect private log")
        try:
            with opener.open(url + "/health", timeout=2) as response:
                if response.status == 200 and json.load(response).get("status") == "ok":
                    if proc.poll() is None:
                        return
        except (OSError, ValueError, urllib.error.URLError):
            pass
        time.sleep(1)
    raise TimeoutError("dedicated server did not become ready; inspect private log")


def stop_child(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=15)


def run(args):
    if not 1024 <= args.port <= 65535 or not 1 <= args.ubatch <= args.batch:
        raise ValueError("invalid port or batch settings")
    if min(args.contexts) < 1 or max(args.contexts) + args.output_tokens >= 262144:
        raise ValueError("context outside fixed window")
    if len(set(args.contexts)) != len(args.contexts) or len(set(args.modes)) != len(args.modes):
        raise ValueError("duplicate matrix cells")
    if args.repeats < 1 or args.output_tokens < 2 or args.startup_timeout <= 0 or args.timeout <= 0:
        raise ValueError("invalid measurement settings")
    sampling_settings(args.sampling_profile,args.output_tokens,args.seed)
    task_sha = suffix_identity(args.suffix_file)
    if args.phase in KERNEL_CHECK_PHASES and args.profile:
        raise ValueError("kernel parity diagnostics must not be combined with timing instrumentation")
    if args.profile and len(args.contexts) != 1:
        raise ValueError("use one context per profiling invocation")
    if args.phase in AUTO_MOE_PHASES + TEST12_PHASES + TEST13_PHASES + TEST14_PHASES + TEST15_PHASES + TOPK_PHASES + COMPACT_TILE_PHASES and len(args.contexts)!=1:
        raise ValueError("use one context per cumulative profile/optimization qualification invocation")
    for mode in args.modes:
        validate_cell(args.phase, mode, args.sampling_profile)
    source = validate_mtp_source(args)
    if any(m in DFLASH_MODES or m == DUAL_MODE for m in args.modes) and args.dflash_head is None:
        raise ValueError("explicit reviewed local DFlash2 drafter required")
    args.server = resolve_server(args.server)
    if args.server.name.lower() != "llama-server.exe":
        raise ValueError("explicit local llama-server.exe required")
    args.model = args.model.resolve(strict=True)
    args.corpus = args.corpus.resolve(strict=True)
    if args.suffix_file:
        args.suffix_file = args.suffix_file.resolve(strict=True)
    if args.head:
        args.head = args.head.resolve(strict=True)
    if args.dflash_head:
        args.dflash_head = args.dflash_head.resolve(strict=True)
    args.out = args.out.resolve()
    if args.out.exists():
        raise FileExistsError("new evidence directory required")
    port_free(args.port)
    # Reject known incompatible headers before hashing large model files.
    header_evidence = preflight(args.model, args.head, args.dflash_head)
    if source == "embedded" and header_evidence["model"]["nextn_layers"] != 1:
        raise ValueError("embedded MTP requires declared prediction layers in the target GGUF")
    # Pin all engine components, model shards, corpus and separately supplied head.
    runtime=verify_runtime(args.server.parent,required=source=="embedded" and args.phase in EMBEDDED_AUTO_PHASES)
    validate_embedded_runtime(source,args.phase,runtime)
    engine_id, engines = identity([args.server.parent / name for name in ENGINE_FILES])
    model_id, models = identity(gguf_shards(args.model))
    head_id, heads = identity(gguf_shards(args.head)) if args.head else (None, [])
    dflash_id, dflash_files = identity(gguf_shards(args.dflash_head)) if args.dflash_head else (None, [])
    if args.dflash_head and (len(dflash_files) != 1 or dflash_files[0]["sha256"] != header_evidence["dflash_head"]["expected_sha256"]):
        raise ValueError("DFlash2 bytes do not match reviewed Gufo model-card SHA-256")
    corpus_hash = sha(args.corpus)
    args.out.mkdir(parents=True)
    manifest = {"schema": MATRIX_SCHEMA, "launch_profile": PROFILE_ID, "phase": args.phase, "profile": args.profile,
                "model_header_preflight": header_evidence, "mtp_source": source,
                "kernel_parity_diagnostic": args.phase in KERNEL_CHECK_PHASES,
                "engine_id": engine_id, "engine_files": dict(zip(ENGINE_FILES, engines)), "runtime_identity":runtime,
                "model_id": model_id, "model_shards": models, "head_id": head_id, "head_shards": heads,
                "dflash_head_id": dflash_id, "dflash_head_files": dflash_files,
                "corpus_sha256": corpus_hash, "suffix_sha256":task_sha, "sampling_profile":args.sampling_profile,
                "seed":args.seed, "contexts": args.contexts, "modes": args.modes,
                "batch": args.batch, "ubatch": args.ubatch, "repeats": args.repeats,
                "output_tokens": args.output_tokens, "context_window": 262144,
                "target_kv": "q8_0/q8_0", "draft_kv": "f16/f16", "loader": "none/on-direct",
                "runs": {}, "state": "IN_PROGRESS",
                "limitations": ["Engine files hashed, effective runtime and GPU settings require log review",
                                "Inherited LLAMA/GGML/STRIX/Q4R overrides cleared; pinned launcher gates explicitly restored",
                                "Only pinned CLI contract supported; older engine may reject flags",
                                "Profiled measurements are diagnostic, not comparable to throughput runs"]}
    manifest_path = args.out / "matrix.json"
    def save():
        temp = manifest_path.with_suffix(".tmp")
        temp.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        temp.replace(manifest_path)
    save()
    try:
        for mode in args.modes:
            port_free(args.port)
            env, controls = child_env(os.environ, args.phase, mode, args.profile)
            bind_private_sidecar(env, mode, args.dflash_head)
            log = args.out / f"{mode}.private.log"
            report = args.out / f"{mode}.json"
            manifest["runs"][mode] = {"controls": controls, "proposer_source": proposer_source(mode, source), "state": "RUNNING"}
            save()
            print(f"Starting dedicated server: {args.phase}/{mode}", flush=True)
            with log.open("xb") as f:
                proc = subprocess.Popen(command(args, mode), cwd=args.server.parent, env=env,
                                        stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
                try:
                    url = f"http://127.0.0.1:{args.port}"
                    wait_ready(proc, url, args.startup_timeout)
                    subprocess.run([sys.executable, str(Path(__file__).with_name("direct_bench.py")),
                                    "--url", url, "--corpus", str(args.corpus), "--out", str(report),
                                    "--label", args.phase + "-" + mode, "--model-identity", model_id,
                                    "--engine-identity", engine_id, "--mtp", mode,
                                    "--contexts", *map(str, args.contexts), "--repeats", str(args.repeats),
                                    "--output-tokens", str(args.output_tokens), "--timeout", str(args.timeout),
                                    "--sampling-profile", args.sampling_profile, "--seed", str(args.seed)] +
                                    (["--suffix-file", str(args.suffix_file)] if args.suffix_file else []),
                                   check=True)
                    if proc.poll() is not None:
                        raise RuntimeError("server exited during benchmark")
                finally:
                    stop_child(proc)
            if verify_runtime(args.server.parent)!=runtime:
                raise RuntimeError("local runtime changed during matrix")
            if sha(args.corpus) != corpus_hash or suffix_identity(args.suffix_file) != task_sha:
                raise RuntimeError("benchmark input changed during matrix")
            support = summarize_file(log,summarize)
            support_path = args.out / f"{mode}.support.json"
            with support_path.open("x", encoding="utf-8") as f:
                json.dump(support, f, indent=2, allow_nan=False)
            require_clean_ingestion(support)
            require_feature_evidence(support, mode, args.phase)
            manifest["runs"][mode].update(state="KERNEL_CHECK_PASS_REVIEW_LOGS" if args.phase in KERNEL_CHECK_PHASES else "CLIENT_PASS_REVIEW_LOGS", report_sha256=sha(report),
                                          support_sha256=sha(support_path))
            save()
        manifest["state"] = "KERNEL_CHECK_PASS_REVIEW_LOGS" if args.phase in KERNEL_CHECK_PHASES else "CLIENT_PASS_REVIEW_LOGS"
    except BaseException:
        manifest["state"] = "INCOMPLETE"
        for run in manifest["runs"].values():
            if run["state"] == "RUNNING":
                run["state"] = "FAILED_OR_INTERRUPTED"
        raise
    finally:
        save()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("server", "model", "corpus", "out"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--head", type=Path)
    p.add_argument("--mtp-source", choices=("sidecar","embedded"), default="sidecar",
                   help="Explicit internal MTP (baseline or Test18 automatic fixed-width profile) or existing sidecar mode")
    p.add_argument("--suffix-file", type=Path)
    p.add_argument("--sampling-profile", choices=SAMPLING_PROFILES, default="greedy")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--dflash-head", type=Path)
    p.add_argument("--phase", choices=PHASES, default="baseline")
    p.add_argument("--modes", nargs="+", choices=MODES, default=["off", "fixed1", "fixed2"])
    p.add_argument("--contexts", nargs="+", type=int, default=[8192, 200000])
    p.add_argument("--port", type=int, default=19081)
    p.add_argument("--batch", type=int, default=2048)
    p.add_argument("--ubatch", type=int, default=2048)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--output-tokens", type=int, default=512)
    p.add_argument("--startup-timeout", type=float, default=1200)
    p.add_argument("--timeout", type=float, default=1800)
    p.add_argument("--profile", action="store_true")
    args = p.parse_args()
    run(args)


if __name__ == "__main__":
    main()
