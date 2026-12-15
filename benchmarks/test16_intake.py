"""Developer-only first-pass Test16 real-system evidence intake.

Use one private ordinary Studio/server log per model process. Never emit raw
log lines, user paths, prompts, names, IDs or inferred benchmark PASS.
"""
import argparse,json
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
from support_report import summarize

FAMILIES={"qwen4":1,"flash_next":2}
FAULTS=("pathfix_engine_load_error","pathfix_preflight_error","model_load_error_signature",
    "gpu_api_error_signature","out_of_memory_signature","windows_access_violation_signature",
    "nearby_rocblas_tensile_access_violation_signatures","qsa_block_capacity_assertion_signature",
    "checkpoint_restore_abort_signature","checkpoint_slot_restore_failed_signature","checkpoint_restore_trace_invalid")
DISPATCH_PREFIXES=("qsa.graph.","qsa.score_dispatch.","qsa.select.","qsa.score_graph.","qsa.match.","qsa.rank_native.","gdn.alpha_native.launch","hc.late_tail_native.launch","qsa.restore_layout_ranked","qsa.pair.","qsa.dpp.","qsa.wave32_decode","qsa.direct_prefill","q8.reuse.",
    "q8.narrow.","q8.direct_scan.","q8.compact_moe","moe.scan.","flash.compact.","flash.q8_reuse.","flash.lowbit_reuse.",
    "ple.small.","ple.io_reuse","ple.tail_reuse","ple.hash.","topk.tie_dispatch.")
def assess(report,expected):
    if expected not in FAMILIES:raise ValueError("unknown requested model family")
    counts=report["marker_counts"];shapes=report["last_shapes"]
    triage=report["triage"];runtime=report["runtime"];target=runtime["target_context_end_observations"]
    issues=[]
    try:require_clean_ingestion(report)
    except ValueError:issues.append("INCOMPLETE_OR_EMPTY_INGESTION")
    launches=triage["pathfix_launch_markers"]
    if launches!=1:issues.append("MISSING_LAUNCH_MARKER" if launches==0 else "MULTIPLE_LAUNCH_MARKERS")
    # These are startup markers. Repetition suggests concatenation/restart;
    # neither exact-one nor a user supplied model role authenticates a process.
    for marker in ("perf.auto","runtime.defaults","moe.defaults"):
        n=counts.get(marker,0)
        if n!=1:issues.append(("MISSING_" if n==0 else "REPEATED_")+marker.upper().replace(".","_"))
    expected_family=FAMILIES[expected]
    auto=shapes.get("perf.auto",{})
    observed_family=auto.get("family")
    if observed_family!=expected_family:issues.append("AUTOMATIC_PROFILE_FAMILY_NOT_ESTABLISHED")
    if auto and auto.get("master") not in (-1,1):issues.append("AUTOMATIC_PROFILE_NOT_ACTIVE")
    if auto and auto.get("requested")!=auto.get("effective"):issues.append("AUTOMATIC_PROFILE_EFFECTIVE_DIFFERS")
    for marker in ("runtime.defaults","moe.defaults"):
        f=shapes.get(marker,{}).get("family")
        # Disabled/isolated profile uses family 0. Do not equate this with a
        # model mismatch; flag as different profile evidence.
        if f!=expected_family:issues.append(marker.upper().replace(".","_")+"_FAMILY_DIFFERS")
    if counts.get("runtime.invalid") or counts.get("moe.defaults_invalid") or counts.get("perf.auto_invalid") or counts.get("qsa.route_invalid") or counts.get("q8.direct_scan_invalid") or counts.get("qsa.rank_native_invalid") or counts.get("gdn.alpha_native_invalid") or counts.get("hc.late_tail_native_invalid") or counts.get("fabric.alloc_invalid") or triage["signature_counts"].get("pathfix_unparsed"):
        issues.append("MALFORMED_KNOWN_MARKERS")
    if counts.get("kernel.parity_failure"):issues.append("NATIVE_PARITY_FAILURE_OBSERVED")
    if counts.get("test26.research_observations"):issues.append("TEST26_DIAGNOSTIC_MARKERS_PRESENT")
    if counts.get("test25.research_observations"):issues.append("TEST25_DIAGNOSTIC_MARKERS_PRESENT")
    if counts.get("test24.research_observations"):issues.append("TEST24_DIAGNOSTIC_MARKERS_PRESENT")
    if counts.get("test23.research_observations"):issues.append("TEST23_DIAGNOSTIC_MARKERS_PRESENT")
    if counts.get("test22.research_observations"):issues.append("TEST22_DIAGNOSTIC_MARKERS_PRESENT")
    if counts.get("test21.research_observations"):issues.append("TEST21_DIAGNOSTIC_MARKERS_PRESENT")
    if counts.get("test26.research_invalid"):issues.append("TEST26_DIAGNOSTIC_EVIDENCE_REQUIRES_REVIEW")
    if counts.get("test25.research_invalid"):issues.append("TEST25_DIAGNOSTIC_EVIDENCE_REQUIRES_REVIEW")
    if counts.get("test24.research_invalid"):issues.append("TEST24_DIAGNOSTIC_EVIDENCE_REQUIRES_REVIEW")
    if counts.get("test23.research_invalid"):issues.append("TEST23_DIAGNOSTIC_EVIDENCE_REQUIRES_REVIEW")
    if counts.get("test22.research_invalid"):issues.append("TEST22_DIAGNOSTIC_EVIDENCE_REQUIRES_REVIEW")
    if counts.get("test21.research_invalid"):issues.append("TEST21_DIAGNOSTIC_EVIDENCE_REQUIRES_REVIEW")
    if counts.get("test20.research_observations"):issues.append("TEST20_DIAGNOSTIC_MARKERS_PRESENT")
    if counts.get("test20.research_invalid"):issues.append("TEST20_DIAGNOSTIC_EVIDENCE_REQUIRES_REVIEW")
    if counts.get("test19.research_observations"):issues.append("TEST19_DIAGNOSTIC_MARKERS_PRESENT")
    if counts.get("test19.research_invalid"):issues.append("TEST19_DIAGNOSTIC_EVIDENCE_REQUIRES_REVIEW")
    if any(v and k.startswith("q8.direct_scan") for k,v in counts.items()):issues.append("RESEARCH_DIRECT_SCAN_MARKERS_PRESENT")
    if any(v and k.startswith("qsa.rank_native") for k,v in counts.items()):issues.append("RESEARCH_QSA_RANK_MARKERS_PRESENT")
    if any(v and k.startswith("gdn.alpha_native") for k,v in counts.items()):issues.append("RESEARCH_GDN_ALPHA_MARKERS_PRESENT")
    if any(v and k.startswith("hc.late_tail_native") for k,v in counts.items()):issues.append("RESEARCH_HC_LATE_TAIL_MARKERS_PRESENT")
    if any(v and k.startswith("fabric.alloc") for k,v in counts.items()):issues.append("RESEARCH_FABRIC_ALLOC_MARKERS_PRESENT")
    flags={k:triage["signature_counts"][k] for k in FAULTS if triage["signature_counts"].get(k)}
    if flags:issues.append("FAULT_SIGNATURES_REQUIRE_PRIVATE_REVIEW")
    if report["gpu_timeline"]["accepted_windows"] or report["gpu_timeline"]["rejected_windows"] or report["gpu_timeline"]["orphan_rows"]:
        issues.append("GPU_TIMELINE_INSTRUMENTATION_PRESENT")
    # All check markers are distinct from timing; do not rank these logs.
    if any(v and ("_check" in k or ".check" in k) for k,v in counts.items()):issues.append("PARITY_CHECK_MARKERS_PRESENT")
    if not counts.get("runtime.request") and not counts.get("runtime.progress"):issues.append("NO_GENERATION_MARKERS")
    # Distinguish no relevant data from descriptive data and disqualified
    # attribution. Keep all observed numeric measurements even on failure.
    p=target["progress"]
    if expected!="qwen4":near_state="NOT_APPLICABLE_TO_PRIMARY_TARGET"
    elif issues:near_state="REVIEW_REQUIRED"
    elif not p["events"]:near_state="NO_PROGRESS_WINDOWS_IN_TARGET_END_RANGE"
    else:near_state="OBSERVED_WINDOWS_ONLY"
    dispatch={k:v for k,v in counts.items() if v and k.startswith(DISPATCH_PREFIXES) and "_check" not in k and ".check" not in k}
    return dict(expected_model_role=expected,observed_auto_family=observed_family,
        state="REVIEW_REQUIRED" if issues else "ORDINARY_LOG_OBSERVATION_ONLY",issues=issues,
        launch_markers=launches,fault_signature_counts=flags,observed_dispatch_markers=dispatch,
        observed_allocation_dependency_markers={k:v for k,v in counts.items() if k in ("gdn.alpha_native.dt_registration","hc.late_tail_native.dep_registration") and v},
        target_context_state=near_state,target_context_end_observations=target,
        restore_followthrough=triage["restore_followthrough"],
        speculation_counter_observations=runtime["speculation_counter_observations"],
        physical_parity="NOT_ESTABLISHED",controlled_200k_performance="NOT_ESTABLISHED",
        multi_hour_stability="NOT_ESTABLISHED",flash_next_long_vision="NOT_ESTABLISHED",
        support=report)
def read_log(path,expected):
    return assess(summarize_file(path,summarize),expected)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--qwen-log",type=Path)
    p.add_argument("--flash-log",type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    if not a.qwen_log and not a.flash_log:p.error("provide at least one private log")
    if a.qwen_log and a.flash_log and a.qwen_log.samefile(a.flash_log):p.error("separate model process logs required")
    result=dict(schema=1,state="DEVELOPER_INTAKE_NOT_RELEASE_QUALIFICATION",
        qwen4=read_log(a.qwen_log,"qwen4") if a.qwen_log else None,
        flash_next=read_log(a.flash_log,"flash_next") if a.flash_log else None,
        limitations=["Expected model roles supplied by developer; not authenticated model or engine identity.",
            "One launch/startup marker each is a consistency check, not proof of log completeness or single process.",
            "Normal log observations do not establish parity, controlled throughput, uninterrupted duration or vision execution.",
            "No raw lines or paths retained. Private review of fault signatures and model/settings remains required."])
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
