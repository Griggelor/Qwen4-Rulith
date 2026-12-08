"""Gate a limited engine-only diagnostic delivery on reviewed build evidence."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
from engine_candidate import PAYLOAD, check_file
from stage_runtime import manifest_entry

SCOPE = "ENGINE_ONLY_DIAGNOSTIC_TEST_CANDIDATE"
SUPPLEMENT = "licenses/Q4R-LICENSE-EVIDENCE.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def validate(c, e, patches, p):
    if (p["schema"] != 1 or p["scope"] != SCOPE or c["schema"] != 1
            or c["state"] != "ENGINE_CANDIDATE_LOCAL_ONLY" or set(c["payload"]) != PAYLOAD):
        raise ValueError("unexpected policy or candidate")
    if (e["state"] != "EVIDENCE_ONLY_NOT_LICENSE_CLEARANCE" or e["project_commit"] != c["project_commit"]
            or e["source_lock"] != c["source_lock"]):
        raise ValueError("evidence/contract identity mismatch")
    if any(v["state"] != "TEXT" or not v["text"] for v in e["sdk_notice_candidates"].values()):
        raise ValueError("missing SDK notice text")
    if any(not v["text"] for v in e["upstream_additional_notices"].values()):
        raise ValueError("missing upstream notice text")
    values = {"dependencies": c["local_dependencies"], "source_lock": c["source_lock"],
              "sdk_packages": sorted(e["sdk_packages"], key=lambda x: x["name"]),
              "sdk_notices": {k:v["sha256"] for k,v in e["sdk_notice_candidates"].items()},
              "extra_notices": {k:v["sha256"] for k,v in e["upstream_additional_notices"].items()},
              "external_imports": c["external_imports"],
              "payload_notices": {k:v for k,v in c["payload"].items() if k.startswith("licenses/")}}
    actual = {k:fingerprint(v) for k,v in values.items()}
    if actual != p["fingerprints"]:
        raise ValueError("reviewed inventory changed: " + ", ".join(sorted(k for k in actual if actual[k] != p["fingerprints"].get(k))))
    if set(patches) != set(p["patches"]):
        raise ValueError("patch evidence missing")
    for name, required in p["patches"].items():
        if any(patches[name].get(k) != v for k,v in required.items()):
            raise ValueError("reviewed patch changed: " + name)
    for name, ref in p["reference_notices"].items():
        if git_blob(ref["text"].encode("utf-8")) != ref["git_blob_sha1"]:
            raise ValueError("reference notice digest mismatch: " + name)
    return actual


def link_evidence(build):
    # Only loopback HTTP is needed for this diagnostic. Refuse unreviewed TLS linkage.
    ninja = (build / "build.ninja").read_text(encoding="utf-8")
    if re.search(r"\bCPPHTTPLIB_OPENSSL_SUPPORT\b", ninja):
        raise ValueError("unreviewed TLS linkage")
    libs = []
    for line in ninja.splitlines():
        if line.startswith("  LINK_LIBRARIES ="):
            libs.extend(re.findall(r"(?i)([A-Za-z0-9_.+-]+\.(?:lib|a))(?=[\s\"']|$)", line))
    if not libs:
        raise ValueError("missing native linker evidence")
    if any(re.search(r"(?i)(libcrypto|libssl|boringssl|libressl)", lib) for lib in libs):
        raise ValueError("unreviewed TLS library")
    return sorted(set(libs), key=str.lower)


def export(candidate, audit, trace, build, policy, output):
    c = read(candidate / "runtime-contract.json")
    e = read(audit / "license-evidence.json")
    patches = {name:read(trace / name) for name in policy["patches"]}
    verified = validate(c, e, patches, policy)
    libs = link_evidence(build)
    actual = {p.relative_to(candidate).as_posix() for p in candidate.rglob("*") if p.is_file()}
    if actual != PAYLOAD | {"runtime-contract.json"}:
        raise ValueError("unexpected candidate file")
    for name, entry in c["payload"].items():
        if check_file(candidate, name, entry) != "MATCH":
            raise ValueError("payload hash mismatch")
    if output.exists():
        raise FileExistsError("new delivery directory required")
    output.mkdir(parents=True)
    for name in sorted(PAYLOAD):
        dest = output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(candidate / name, dest)
        if check_file(output, name, c["payload"][name]) != "MATCH":
            raise ValueError("delivery copy mismatch")
    e.update(delivery_policy=policy, reviewed_fingerprints=verified, native_link_library_basenames=libs)
    (output / SUPPLEMENT).write_text(json.dumps(e, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    c["supplemental_notices"] = {SUPPLEMENT:manifest_entry(output / SUPPLEMENT, "supplemental notice")}
    c["test_delivery"] = {"scope": SCOPE, "reviewed_run": policy["reviewed_run"],
                         "full_runtime_distribution": "BLOCKED", "gpu_test": "NOT_RUN",
                         "effective_abi": "NOT_RUN", "release": False}
    (output / "runtime-contract.json").write_text(json.dumps(c, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    files = {p.relative_to(output).as_posix():manifest_entry(p, "engine-only delivery")
             for p in sorted(output.rglob("*")) if p.is_file()}
    if set(files) != PAYLOAD | {SUPPLEMENT, "runtime-contract.json"}:
        raise ValueError("unexpected final delivery payload")
    (output / "delivery-manifest.json").write_text(json.dumps({
        "schema": 1, "scope": SCOPE, "project_commit": c["project_commit"],
        "source_lock": c["source_lock"], "reviewed_audit": policy["reviewed_artifact"],
        "files": files, "patches": patches, "link_library_basenames": libs,
        "gpu_test": "NOT_RUN", "runtime_redistribution": "BLOCKED",
        "limitations": ["Engine files only; exact matching separately obtained dependencies required",
                        "Not a standalone runtime or stable release", "No GPU, Unsloth or correctness claim",
                        "Contemporaneous ROCm source reference does not prove exact wheel source mapping"]
    }, indent=2) + "\n", encoding="utf-8")
    print("Engine-only diagnostic test artifact staged; no runtime DLLs or packs copied")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("candidate", "audit", "trace", "build", "policy", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    export(a.candidate, a.audit, a.trace, a.build, read(a.policy), a.output)


if __name__ == "__main__":
    main()
