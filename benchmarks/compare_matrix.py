"""Compare completed unprofiled matrix cells; reject uncontrolled comparisons."""
import argparse
import hashlib
import json
import math
import statistics
from pathlib import Path

from run_matrix import PHASES, PROFILE_ID, MATRIX_SCHEMA, MODES, DFLASH_MODES, child_env, validate_cell, NATIVE_EVIDENCE_PHASES, KERNEL_CHECK_PHASES, proposer_source, EMBEDDED_PHASES, validate_embedded_runtime
from support_report import require_feature_evidence, AUTO_MOE_PHASES, TEST12_PHASES, TEST13_PHASES, TEST14_PHASES, TEST15_PHASES, TOPK_PHASES, COMPACT_TILE_PHASES
from benchmark_modes import DUAL_MODE
from direct_bench import sampling_settings, decode_steps_tps, DECODE_RATE_BASIS, validate_speculation
from runtime_identity import compare_records
from log_input import require_clean_ingestion

COMPARE_KEYS = ("model_id", "head_id", "dflash_head_id", "corpus_sha256", "suffix_sha256", "sampling_profile", "seed", "contexts", "batch", "ubatch",
                "repeats", "output_tokens", "context_window", "target_kv", "draft_kv", "loader")
ALLOWED_MODE = MODES


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_sha(path, expected):
    with path.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    require(actual == expected, "measurement file digest mismatch")


def recorded_mtp_source(manifest, mode):
    source = manifest.get("mtp_source", "sidecar" if manifest.get("head_id") else "off")
    require(source in ("off", "sidecar", "embedded"), "unknown MTP source")
    require((source == "sidecar") == bool(manifest.get("head_id")), "MTP source/sidecar identity mismatch")
    if source == "embedded":
        nextn = manifest.get("model_header_preflight", {}).get("model", {}).get("nextn_layers")
        require(type(nextn) is int and nextn == 1 and manifest.get("phase") in EMBEDDED_PHASES
                and (mode == "off" or mode.startswith("fixed"))
                and not manifest.get("dflash_head_id"), "embedded MTP header or phase/mode mismatch")
        validate_embedded_runtime(source,manifest.get("phase"),manifest.get("runtime_identity"))
    if "mtp_source" in manifest:
        require(manifest["runs"][mode].get("proposer_source") == proposer_source(mode, source),
                "recorded proposer source mismatch")
    return source


def read_cell(directory, mode):
    require(mode in ALLOWED_MODE, "unsupported matrix mode")
    manifest = json.loads((directory / "matrix.json").read_text(encoding="utf-8"))
    require(manifest["schema"] == MATRIX_SCHEMA and manifest.get("launch_profile") == PROFILE_ID
            and manifest["state"] == "CLIENT_PASS_REVIEW_LOGS",
            "incomplete matrix")
    require(manifest["profile"] is False, "profiled run is not a throughput benchmark")
    require(manifest["phase"] in PHASES, "unsupported phase")
    require(manifest["phase"] not in KERNEL_CHECK_PHASES and not manifest.get("kernel_parity_diagnostic", False),
            "kernel parity diagnostics are not throughput benchmarks")
    require(manifest["phase"] not in AUTO_MOE_PHASES + TEST12_PHASES + TEST13_PHASES + TEST14_PHASES + TEST15_PHASES + TOPK_PHASES + COMPACT_TILE_PHASES or len(manifest["contexts"])==1,
            "Native profile/optimization markers must bind to one occupied context")
    run = manifest["runs"][mode]
    source = recorded_mtp_source(manifest, mode)
    if source == "embedded" and mode != "off":
        require("support_sha256" in run, "embedded MTP requires hashed support evidence")
    require(run["state"] == "CLIENT_PASS_REVIEW_LOGS", "incomplete cell")
    _, expected_controls = child_env({}, manifest["phase"], mode)
    require(run["controls"] == expected_controls, "unexpected effective launch control declaration")
    validate_cell(manifest["phase"], mode, manifest["sampling_profile"])
    if "support_sha256" in run or mode in ("adaptive", DUAL_MODE) or mode in DFLASH_MODES or manifest["phase"] in ("mtp-no-history-copy", "mtp-scoped-profile") + NATIVE_EVIDENCE_PHASES:
        if mode == DUAL_MODE:
            require(manifest["head_id"] and manifest["dflash_head_id"], "both dual sidecar identities required")
        support_path = directory / (mode + ".support.json")
        verify_sha(support_path, run["support_sha256"])
        support = json.loads(support_path.read_text(encoding="utf-8"))
        require_clean_ingestion(support,allow_legacy=True)
        require_feature_evidence(support, mode, manifest["phase"])
    path = directory / (mode + ".json")
    verify_sha(path, run["report_sha256"])
    report = json.loads(path.read_text(encoding="utf-8"))
    profile, seed = manifest["sampling_profile"], manifest["seed"]
    require(report["schema"] == 3 and report["mode"] == "raw_completion_" + profile + "_cold"
            and report["sampling_profile"] == profile and report["seed"] == seed
            and report["suffix_sha256"] == manifest["suffix_sha256"]
            and report["sampling_requested"] == sampling_settings(profile, manifest["output_tokens"], seed),
            "unsupported or uncontrolled benchmark report")
    require(report["model_identity_declared"] == manifest["model_id"]
            and report["engine_identity_declared"] == manifest["engine_id"]
            and report["context_window_declared"] == manifest["context_window"]
            and report["mtp_mode_declared"] == mode, "matrix/report identity mismatch")
    rows = {}
    for row in report["rows"]:
        n, repeat = row["prompt_tokens"], row["repeat"]
        require(type(n) is int and type(repeat) is int and n in manifest["contexts"],
                "unexpected context/repeat")
        if repeat == -1:
            continue
        require(0 <= repeat < manifest["repeats"] and (n, repeat) not in rows,
                "duplicate or invalid repeat")
        require(row["output_tokens"] == manifest["output_tokens"], "output budget mismatch")
        t = row["timings"]
        require(t["cache_n"] == 0 and t["prompt_n"] == n and t["predicted_n"] == row["output_tokens"],
                "cold context or output counters inconsistent")
        require(type(t["predicted_ms"]) in (int, float) and math.isfinite(t["predicted_ms"])
                and t["predicted_ms"] > 0, "invalid decode timing")
        require(type(t["prompt_ms"]) in (int, float) and math.isfinite(t["prompt_ms"])
                and t["prompt_ms"] > 0, "invalid prefill timing")
        require(type(row["request_seconds"]) in (int, float) and math.isfinite(row["request_seconds"])
                and row["request_seconds"] > 0, "invalid total timing")
        # Recompute from raw timings, including legacy schema-3 reports
        # whose stored decode_tps used all n output tokens.
        basis=report.get("decode_rate_basis")
        require(basis in (None,DECODE_RATE_BASIS),"unknown decode timing basis")
        rate=decode_steps_tps(row["output_tokens"],t)
        if basis==DECODE_RATE_BASIS:
            require(row.get("decode_rate_basis")==basis and row.get("decode_steps")==row["output_tokens"]-1
                    and type(row.get("decode_tps")) in (int,float) and math.isclose(row["decode_tps"],rate,rel_tol=1e-9),
                    "derived decode counters inconsistent")
        spec=validate_speculation(t,mode)
        require(all(row["speculation"].get(k)==spec[k] for k in ("drafted","accepted")),"speculation counters inconsistent")
        rows[(n, repeat)] = row
    expected = {(n, i) for n in manifest["contexts"] for i in range(manifest["repeats"])}
    require(set(rows) == expected, "missing measured rows")
    return manifest, run, report, rows


def compare(a, b, mode_a, mode_b, allow_engine_change=False, allow_head_change=False):
    ma, ra, ba, rows_a = read_cell(a, mode_a)
    mb, rb, bb, rows_b = read_cell(b, mode_b)
    source_a, source_b = recorded_mtp_source(ma, mode_a), recorded_mtp_source(mb, mode_b)
    require(source_a == source_b, "uncontrolled MTP source difference")
    if allow_head_change:
        require(source_a == "sidecar" and not allow_engine_change and ma["engine_id"] == mb["engine_id"]
                and ma["phase"] == mb["phase"] and mode_a == mode_b and mode_a != "off" and mode_a not in DFLASH_MODES
                and ma["head_id"] and mb["head_id"] and ma["head_id"] != mb["head_id"]
                and ra["controls"] == rb["controls"], "head A/B requires only an explicit head change")
    for k in COMPARE_KEYS:
        if k == "head_id" and allow_head_change:
            continue
        require(ma[k] == mb[k], "uncontrolled difference: " + k)
    require(ba["sampling_requested"] == bb["sampling_requested"], "sampling mismatch")
    if not allow_engine_change:
        require(ma["engine_id"] == mb["engine_id"], "engine changed without explicit permission")
    runtime_a,runtime_b=compare_records(ma.get("runtime_identity"),mb.get("runtime_identity"),allow_engine_change)
    factors = []
    if ma["engine_id"] != mb["engine_id"] or runtime_a != runtime_b:
        factors.append("engine")
    if ma["phase"] != mb["phase"]:
        factors.append("phase")
    if mode_a != mode_b:
        factors.append("speculation")
    if ma["head_id"] != mb["head_id"]:
        factors.append("head")
    scope = factors[0] if len(factors) == 1 else "combined" if factors else "repeat"
    controls_a, controls_b = ra["controls"], rb["controls"]
    changes = {k: {"a": controls_a.get(k), "b": controls_b.get(k)}
               for k in sorted(controls_a.keys() | controls_b.keys()) if controls_a.get(k) != controls_b.get(k)}
    # A phase is a declared configuration, not necessarily one kernel or one
    # effective setting. The automatic profile can add unlisted default bits.
    topk = any(m["phase"] == "topk-tie-scan" for m in (ma,mb))
    auto = any(m["phase"] in AUTO_MOE_PHASES + ("auto-profile",) for m in (ma,mb))
    attribution = {
        "scope": "NET_CONFIGURATION_ONLY",
        "automatic_profile_present": auto,
        "topk_tie_activation": "HOST_ADMISSION_ONLY" if topk else "NOT_REQUESTED",
        "device_kernel_gain": "NOT_ESTABLISHED",
        "changed_declared_control_count": len(changes),
    }
    require(set(rows_a) == set(rows_b), "measurement grid mismatch")
    out = []
    for n in ma["contexts"]:
        samples_a, samples_b = [], []
        for i in range(ma["repeats"]):
            x, y = rows_a[(n,i)], rows_b[(n,i)]
            require(x["prompt_token_hash"] == y["prompt_token_hash"], "prompt token hash mismatch")
            samples_a.append(x)
            samples_b.append(y)
        def aggregate(samples):
            rates = [decode_steps_tps(r["output_tokens"],r["timings"]) for r in samples]
            total = sum(r["speculation"]["drafted"] for r in samples)
            accepted = sum(r["speculation"]["accepted"] for r in samples)
            return {"median_decode_tps": statistics.median(rates), "min_decode_tps": min(rates),
                    "max_decode_tps": max(rates), "median_prefill_tps": statistics.median(
                        n * 1000 / r["timings"]["prompt_ms"] for r in samples),
                    "median_request_seconds": statistics.median(r["request_seconds"] for r in samples),
                    "median_end_to_end_output_tps": statistics.median(r["output_tokens"]/r["request_seconds"] for r in samples),
                    "drafted": total, "accepted": accepted,
                    "draft_acceptance_fraction": accepted / total if total else None}
        aa, ab = aggregate(samples_a), aggregate(samples_b)
        hashes_a = {r["output_token_hash"] for r in samples_a}
        hashes_b = {r["output_token_hash"] for r in samples_b}
        match = len(hashes_a | hashes_b) == 1
        greedy = ma["sampling_profile"] == "greedy"
        if greedy:
            state = "COMPARE_REVIEW_REQUIRED" if match else "OUTPUT_DIVERGENCE_REVIEW_REQUIRED"
        elif len(hashes_a) != 1 or len(hashes_b) != 1:
            state = "SAMPLED_REPLAY_DIVERGENCE_REVIEW_REQUIRED"
        else:
            state = "SAMPLED_COMPARISON_REVIEW_REQUIRED"
        out.append({"context": n, "repeats": ma["repeats"], "a": aa, "b": ab,
                    "speedup_decode": ab["median_decode_tps"] / aa["median_decode_tps"],
                    "greedy_output_hash_match_all": match if greedy else None,
                    "same_seed_repeat_match_a": len(hashes_a) == 1,
                    "same_seed_repeat_match_b": len(hashes_b) == 1,
                    "cross_cell_hash_match_all": match,
                    "state": state})
    return {"schema": 1, "state": "DIAGNOSTIC_COMPARISON_ONLY", "decode_rate_basis": DECODE_RATE_BASIS,
            "a": {"engine_id": ma["engine_id"], "head_id": ma["head_id"], "dflash_head_id":ma["dflash_head_id"], "phase": ma["phase"], "mode": mode_a},
            "b": {"engine_id": mb["engine_id"], "head_id": mb["head_id"], "dflash_head_id":mb["dflash_head_id"], "phase": mb["phase"], "mode": mode_b},
            "head_change_intentional": allow_head_change, "mtp_source": source_a,
            "changed_factors": factors, "comparison_scope": scope, "gain_attribution": attribution,
            "runtime_identity_a":runtime_a,"runtime_identity_b":runtime_b,
            "runtime_identity_recorded_both":runtime_a is not None and runtime_b is not None,
            "sampling_profile":ma["sampling_profile"], "seed":ma["seed"],
            "changed_controls": changes, "contexts": out,
            "limitations": ["Effective settings and runtime identity require private startup log review",
                            "Greedy hash equality is a limited smoke check; sampled cross-mode hashes may legitimately differ",
                            "Same-seed sampled repeatability is diagnostic and does not establish sampling distribution equivalence",
                            "Serial runs are subject to thermal/load drift",
                            "Net configuration speedup is not an individual kernel gain; Top-K timing admission is not device tie-gather activation",
                            "No promotion or release gate inferred from speedup"]}


def screen_200k_decode(comparison, intent=None):
    """Assess a controlled decode comparison against the first Echtsystem target."""
    context = 200000
    min_repeats = 3
    min_speedup = 1.10
    target_tps = 50
    rows = [row for row in comparison["contexts"] if row["context"] == context]
    require(len(rows) == 1, "decode screen requires one exact 200000-token context")
    row = rows[0]
    median_gain = row["speedup_decode"]
    separated = row["b"]["min_decode_tps"] > row["a"]["max_decode_tps"]
    scope = comparison.get("comparison_scope")
    require(intent is None or intent in ("engine", "speculation", "head", "phase", "combined", "repeat"),
            "invalid comparison intent")
    require(intent is None or intent == scope, "comparison intent does not match changed factors")
    if scope not in ("engine", "speculation", "head", "phase"):
        state = "MULTIFACTOR_OR_REPEAT_OBSERVATION_ONLY"
    elif not comparison["runtime_identity_recorded_both"] or row["repeats"] < min_repeats:
        state = "INSUFFICIENT_EVIDENCE"
    elif row["greedy_output_hash_match_all"] is not True:
        state = "GREEDY_OUTPUT_MATCH_REQUIRED"
    elif median_gain < min_speedup:
        state = "BELOW_MEANINGFUL_GAIN"
    elif not separated:
        state = "REPEAT_RANGES_OVERLAP"
    elif comparison.get("gain_attribution", {}).get("topk_tie_activation") == "HOST_ADMISSION_ONLY":
        state = "TOPK_CANDIDATE_GAIN_ONLY"
    elif scope == "phase" and comparison.get("gain_attribution", {}).get("automatic_profile_present"):
        state = "PROFILE_BUNDLE_GAIN_ONLY"
    else:
        state = "MEANINGFUL_DECODE_GAIN_OBSERVED"
    return {"state": state, "comparison_scope": scope,
            "gain_attribution": comparison.get("gain_attribution"), "changed_factors": comparison.get("changed_factors", []),
            "context": context, "repeats_per_arm": row["repeats"],
            "min_repeats_per_arm": min_repeats, "min_median_speedup": min_speedup,
            "median_speedup": median_gain, "repeat_ranges_separated": separated,
            "target_decode_tps": target_tps,
            "candidate_median_meets_target": row["b"]["median_decode_tps"] >= target_tps}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--a", required=True, type=Path)
    p.add_argument("--b", required=True, type=Path)
    p.add_argument("--mode-a", required=True, choices=ALLOWED_MODE)
    p.add_argument("--mode-b", required=True, choices=ALLOWED_MODE)
    p.add_argument("--allow-engine-change", action="store_true")
    p.add_argument("--allow-head-change", action="store_true", help="Isolate an intentional MTP sidecar A/B; same engine, phase and draft cap required")
    p.add_argument("--screen-200k", action="store_true",
                   help="Report the 200K decode gain, repeat spread and 50 t/s target")
    p.add_argument("--screen-intent", choices=("engine", "speculation", "head", "phase", "combined", "repeat"),
                   help="Require this isolated comparison factor; combined/repeat are descriptive only")
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    if a.screen_intent and not a.screen_200k:
        p.error("--screen-intent requires --screen-200k")
    result = compare(a.a, a.b, a.mode_a, a.mode_b, a.allow_engine_change, a.allow_head_change)
    if a.screen_200k:
        result["decode_screen_200k"] = screen_200k_decode(result, a.screen_intent)
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    for row in result["contexts"]:
        print(f"context={row['context']} A={row['a']['median_decode_tps']:.2f} B={row['b']['median_decode_tps']:.2f} "
              f"ratio={row['speedup_decode']:.3f} {row['state']}")
    if a.screen_200k:
        print(result["decode_screen_200k"]["state"])


if __name__ == "__main__":
    main()
