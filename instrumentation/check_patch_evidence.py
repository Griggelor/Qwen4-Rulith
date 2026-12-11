"""Fail before expensive HIP compilation on any reviewed patch evidence drift."""
import argparse
import hashlib
import json
from pathlib import Path

SPECS = {"patch.json":"graph_trace.json", "backend-patch.json":"backend_trace.json",
         "single-adapt-patch.json":"single_adapt.json", "mtp-history-patch.json":"mtp_history.json",
         "dflash-cparams-patch.json":"dflash_cparams.json", "dflash-context-h-patch.json":"dflash_context_h.json",
         "dflash-context-patch.json":"dflash_context.json", "dflash-ext-patch.json":"dflash_ext.json",
         "dflash-graph-h-patch.json":"dflash_graph_h.json", "dflash-anchor-patch.json":"dflash_anchor.json",
         "qsa-hparams-patch.json":"qsa_hparams.json", "qsa-model-patch.json":"qsa_model.json", "qsa-memory-patch.json":"qsa_memory.json", "dmtp-ownership-h-patch.json":"dmtp_ownership_h.json",
         "dmtp-server-cmake-patch.json":"dmtp_server_cmake.json",
         "q8-compact-moe-patch.json":"q8_compact_moe.json",
         "q8-expert-reuse-patch.json":"q8_expert_reuse.json",
         "qsa-direct-prefill-patch.json":"qsa_direct_prefill.json",
         "qsa-direct-prefill-h-patch.json":"qsa_direct_prefill_h.json",
         "qsa-direct-dispatch-patch.json":"qsa_direct_dispatch.json",
         "ple-keep-tail-patch.json":"ple_keep_tail.json",
         "ple-io-pool-patch.json":"ple_io_pool.json", "ple-hash-trace-patch.json":"ple_hash_trace.json",
         "qsa-wave32-decode-patch.json":"qsa_wave32_decode.json",
         "q8-reuse-narrow-patch.json":"q8_reuse_narrow.json",
         "ple-small-direct-patch.json":"ple_small_direct.json",
         "perf-auto-profile-patch.json":"perf_auto_profile.json",
         "flash-moe-compact-patch.json":"flash_moe_compact.json",
         "moe-default-profile-patch.json":"moe_default_profile.json",
         "decode-observability-patch.json":"decode_observability.json", "moe-tail-init-patch.json":"moe_tail_init.json",
         "runtime-default-profile-patch.json":"runtime_default_profile.json", "spec-cli-normalize-patch.json":"spec_cli_normalize.json",
         "qsa-pair-decode-patch.json":"qsa_pair_decode.json", "qsa-pair-default-patch.json":"qsa_pair_default.json",
         "flash-q8-reuse-patch.json":"flash_q8_reuse.json", "flash-q8-default-patch.json":"flash_q8_default.json",
         "qsa-dpp-patch.json":"qsa_dpp.json", "qsa-dpp-default-patch.json":"qsa_dpp_default.json",
         "flash-lowbit-reuse-patch.json":"flash_lowbit_reuse.json", "flash-lowbit-default-patch.json":"flash_lowbit_default.json", "topk-tie-scan-patch.json":"topk_tie_scan.json",
         "qsa-graph-observability-patch.json":"qsa_graph_observability.json",
         "qsa-score-observability-patch.json":"qsa_score_observability.json",
         "qsa-restore-layout-patch.json":"qsa_restore_layout.json",
         "embedded-mtp-profile-patch.json":"embedded_mtp_profile.json",
         "qsa-role-observability-patch.json":"qsa_role_observability.json",
         "qsa-match-observability-patch.json":"qsa_match_observability.json",
         "qsa-score-role-observability-patch.json":"qsa_score_role_observability.json"}


def check(policy, spec_dir, reports=None):
    if set(policy["patches"]) != set(SPECS):
        raise ValueError("unexpected patch inventory")
    for report, name in SPECS.items():
        required = policy["patches"][report]
        raw = (spec_dir / name).read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != required["spec_sha256"]:
            raise ValueError(f"{name} raw SHA-256 mismatch: {digest}; expected {required['spec_sha256']}")
        if reports is not None:
            data = json.loads((reports / report).read_bytes())
            if any(data.get(k) != v for k,v in required.items()):
                raise ValueError(f"{report} reviewed patched source evidence mismatch")
    print("All pinned patch specification bytes and requested source evidence match")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--spec-dir", type=Path, required=True)
    parser.add_argument("--reports", type=Path)
    a = parser.parse_args()
    check(json.loads(a.policy.read_bytes()), a.spec_dir, a.reports)


if __name__ == "__main__":
    main()
