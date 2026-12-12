"""Strict review of exact Test18 research native build evidence, not GPU evidence.

Caller supplies the expected project commit and candidate kind from the
independently inspected GitHub Actions run. Never infer either from the report.
No portable delivery, production admission or inference-performance claim.
"""
import argparse
import json
import re
from pathlib import Path

PINS = {
    "rank": ("QSA_RANK_RESEARCH_BUILD_ONLY",
             "2ab1d067fe278b694fa6335bf91f228407d567006b9bb8265fcf049f9b912f7b",
             "09c1d7c7cc6e94aba3ae00a043b34b7401a5f2e1cd12781d7d3ad82c29e71318"),
    "direct_scan": ("DIRECT_SCAN_RESEARCH_BUILD_ONLY",
                    "7dd14edf46b2175af532d9ca927710165ee3b038f336570a5bb7f712a861f224",
                    "5d29cf6091d50e5c54169fdc27db359ba5e49b40899b124e4b8044875107bc03"),
    "gdn_alpha": ("GDN_ALPHA_RESEARCH_BUILD_ONLY",
                  "ab6621d51464307a2e650ad4390a684122130c0025e71160cdf49ab2e0733a8e",
                  "63e928e06380892f55b3de681a1b74470e154e7f8107da41a71189f6fb668360"),
    "gdn_alpha_dt": ("GDN_ALPHA_DT_RESEARCH_BUILD_ONLY",
                     "63e928e06380892f55b3de681a1b74470e154e7f8107da41a71189f6fb668360",
                     "4cf61fb13de4705cfe6bf6d80aaee85b0c9db8dec17829c71e8a804f0d59d2a9"),
    "hc_late_tail_deps": ("HC_LATE_TAIL_DEPS_RESEARCH_BUILD_ONLY",
                          "a1f739c70efb76c21e4c6f5a20640563a245a25e567859a212b02c27c9015854",
                          "96312f12e98e42278ea6f0cfdb919accb9662da3814dd423a3490c741533c695"),
}
RANK_BLOB = "2a2657007404eec80f91f2811b4d0564c3f57a04"
REFERENCE_INNER = "6097b0fed6ccd376e5c72ea202c939e9f6de6732fe5ca1e5dee0507a420f2005"
OWN = {"llama-server.exe", "llama-server-impl.dll", "llama.dll", "llama-common.dll",
       "ggml.dll", "ggml-base.dll", "ggml-cpu.dll", "ggml-hip.dll", "mtmd.dll"}
LINKED = {"llama-server.exe", "ggml-hip.dll"}
BASE_KEYS = {"schema", "scope", "physical_gpu", "model", "portable_release", "project_commit",
             "original_source_sha256", "candidate_source_sha256", "default", "build_logs",
             "original_object", "candidate_object", "linked_object", "linked", "runtime_smoke"}
LIMITATIONS = [
    "Own linked engine only; exact reviewed CI-local dependencies.",
    "--version does not load a model or execute the candidate planner.",
    "No dynamic-load completeness, physical GPU parity or portable release claim.",
]

GDN_LIMITATIONS = [LIMITATIONS[0], "--version does not load a model or execute the candidate GDN alpha epilogue.", LIMITATIONS[2]]

GDN_DT_LIMITATIONS = [LIMITATIONS[0], "--version does not load a model or execute the GDN alpha dt scheduler or epilogue.", LIMITATIONS[2]]
DT_MODES = ("off","alpha_only","dt_only","alpha_and_dt")
HC_MODES = ("off","tail_only","deps_only","tail_and_deps")
HC_LIMITATIONS = [LIMITATIONS[0], "--version does not load a model or execute the HC late-tail scheduler or epilogue.", LIMITATIONS[2]]

def require(ok, message):
    if not ok:
        raise ValueError(message)

def keys(obj, expected, label):
    require(type(obj) is dict and set(obj) == expected, label + ": unexpected or missing fields")

def hexid(value, n):
    return type(value) is str and re.fullmatch("[0-9a-f]{"+str(n)+"}", value) is not None

def integer(value, low=0):
    return type(value) is int and low <= value <= (1 << 63)-1

def file_record(obj, label, log=False):
    keys(obj, {"bytes", "sha256", "exit"} if log else {"bytes", "sha256"}, label)
    require(integer(obj["bytes"], 1) and hexid(obj["sha256"], 64), label + ": invalid size/hash")
    if log:
        require(type(obj["exit"]) is int and obj["exit"] == 0, label + ": failed build step")

def validate(report, kind, expected_commit):
    require(kind in PINS and hexid(expected_commit, 40), "explicit valid expected run identity required")
    scope, original, candidate = PINS[kind]
    keys(report, BASE_KEYS | ({"original_source_git_blob"} if kind == "rank" else set()), "report")
    require(type(report["schema"]) is int and report["schema"] == 1 and
            report["scope"] == scope and report["project_commit"] == expected_commit,
            "wrong schema, candidate kind or project commit")
    require(report["physical_gpu"] == report["model"] == "NOT_RUN" and
            report["portable_release"] is False and report["default"] == "OFF",
            "build evidence cannot qualify model, GPU or delivery")
    require(report["original_source_sha256"] == original and report["candidate_source_sha256"] == candidate,
            "wrong exact source revision")
    if kind == "rank":
        require(report["original_source_git_blob"] == RANK_BLOB, "wrong rank baseline blob")
    keys(report["build_logs"], {"original", "candidate", "link"}, "build logs")
    for name in sorted(report["build_logs"]):
        file_record(report["build_logs"][name], name + " build log", log=True)
    for name in ("original_object", "candidate_object", "linked_object"):
        file_record(report[name], name)
    require(report["original_object"]["sha256"] != report["candidate_object"]["sha256"] and
            report["original_object"]["sha256"] != report["linked_object"]["sha256"],
            "candidate or final object equals baseline")
    # Final link may legitimately rebuild the candidate; do not require equal
    # hashes to the first candidate object. Record whether it did differ.
    keys(report["linked"], LINKED, "linked binaries")
    for name in sorted(LINKED):
        file_record(report["linked"][name], name)
    runtime = report["runtime_smoke"]
    if kind == "rank":
        require(runtime == "NOT_RUN", "rank gate is link-only, runtime not qualified")
    else:
        keys(runtime, {"reference_id", "reference_inner_sha256", "own_binaries", "pe_audit",
                       "version_smoke", "device_dispatch", "limitations"}, "runtime smoke")
        require(type(runtime["reference_id"]) is int and runtime["reference_id"] == 16535602272 and
                runtime["reference_inner_sha256"] == REFERENCE_INNER and
                runtime["device_dispatch"] == "NOT_RUN" and runtime["limitations"] == (HC_LIMITATIONS if kind=="hc_late_tail_deps" else GDN_DT_LIMITATIONS if kind=="gdn_alpha_dt" else GDN_LIMITATIONS if kind=="gdn_alpha" else LIMITATIONS),
                "reference identity/scope drift")
        keys(runtime["own_binaries"], OWN, "own runtime binaries")
        for name in sorted(OWN):
            file_record(runtime["own_binaries"][name], name)
        require(all(runtime["own_binaries"][n] == report["linked"][n] for n in LINKED),
                "runtime binary differs from actual linked output")
        audit = runtime["pe_audit"]
        keys(audit, {"x64_pe_files", "local_import_symbols_checked", "system_imports", "dynamic_loads"}, "PE audit")
        imports = audit["system_imports"]
        require(integer(audit["x64_pe_files"], len(OWN)) and integer(audit["local_import_symbols_checked"], 1)
                and audit["dynamic_loads"] == "NOT_FULLY_TESTED"
                and type(imports) is list and all(type(x) is str and re.fullmatch(r"[a-z0-9_.-]+\.dll", x) for x in imports)
                and imports == sorted(set(imports)), "invalid PE audit")
        modes=HC_MODES if kind=="hc_late_tail_deps" else DT_MODES if kind=="gdn_alpha_dt" else ("off","on")
        keys(runtime["version_smoke"], set(modes), "runtime smoke modes")
        for mode in modes:
            result = runtime["version_smoke"][mode]
            keys(result, {"exit", "version_marker"}, "runtime " + mode)
            require(type(result["exit"]) is int and result["exit"] == 0 and result["version_marker"] is True,
                    "failed runtime version smoke")
    return {"schema": 1, "kind": kind, "project_commit": expected_commit,
            "build_contract": "PASS", "runtime_version": "NOT_RUN" if kind == "rank" else "PASS",
            "final_object_changed_from_first_candidate":
                report["linked_object"]["sha256"] != report["candidate_object"]["sha256"],
            "linked": report["linked"], "physical_gpu": "NOT_RUN", "model": "NOT_RUN",
            "portable_release": False, "artifact_authentication": "NOT_PERFORMED"}

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON field")
        result[key] = value
    return result

def load(path):
    raw = path.read_bytes()
    require(0 < len(raw) <= 128*1024, "invalid build evidence size")
    return json.loads(raw, object_pairs_hook=unique_object)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence", type=Path, required=True)
    p.add_argument("--kind", choices=PINS, required=True)
    p.add_argument("--commit", required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    result = validate(load(a.evidence), a.kind, a.commit)
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
    print("Q4R_NATIVE_RESEARCH_BUILD_CONTRACT PASS kind="+a.kind+" physical_gpu=NOT_RUN")

if __name__ == "__main__":
    main()
