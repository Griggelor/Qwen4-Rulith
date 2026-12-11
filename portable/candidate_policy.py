"""Derive a version-scoped packaging policy from a reviewed, exact CI candidate.

The historical Test02 policy remains immutable. Never accept arbitrary runtime
dependencies or relax the engine export gate for a new build.
"""
import argparse
import hashlib
import json
import re
import stat
import sys
import zipfile
from pathlib import Path

from package_portable import safe, sha, verify

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from export_engine_test import validate, SCOPE
from engine_candidate import PAYLOAD

SUPPLEMENT = "licenses/Q4R-LICENSE-EVIDENCE.json"
HEX = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
EXPECTED = PAYLOAD | {"delivery-manifest.json", "runtime-contract.json", SUPPLEMENT}
TEST_BRANCHES = {"Test03":"test03-optimization", "Test04":"test04-dflash2", "Test05":"test05-qsa-dmtp", "Test06":"test06-ple", "Test08":"test08-q8-narrow", "Test09":"test09-ple-direct", "Test10":"test10-auto-profile", "Test11":"test11-moe-compact", "Test12":"test12-decode-observability", "Test13":"test13-qsa-pair-decode", "Test14":"test14-integer-reuse", "Test15":"test15-lowbit-reuse", "Test16":"test16-topk-ties", "Test17":"test16-topk-ties", "Test18":"test16-topk-ties"}
BUILD_WORKFLOW = ".github/workflows/windows-graph-trace.yml"
ENGINE_ARTIFACT = "qwen4-rulith-engine-only-test"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def extract_engine(archive, expected_sha, output):
    if not HEX.fullmatch(expected_sha):
        raise ValueError("invalid artifact digest")
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected_sha:
            raise ValueError("engine archive digest mismatch")
    if output.exists():
        raise FileExistsError("new candidate directory required")
    with zipfile.ZipFile(archive) as z:
        entries = z.infolist()
        names = set()
        total = 0
        for e in entries:
            rel = e.filename.rstrip("/") if e.is_dir() else e.filename
            safe(rel)
            if stat.S_ISLNK(e.external_attr >> 16):
                raise ValueError("symbolic link in archive")
            if e.is_dir():
                if not any(n.startswith(rel + "/") for n in EXPECTED):
                    raise ValueError("unexpected archive directory")
                continue
            if rel not in EXPECTED or rel.lower() in names:
                raise ValueError("unexpected or duplicate archive file")
            names.add(rel.lower())
            total += e.file_size
        if names != {n.lower() for n in EXPECTED} or total > 512 * 1024**2:
            raise ValueError("invalid engine inventory or size")
        output.mkdir(parents=True)
        for e in entries:
            if e.is_dir():
                continue
            p = output / safe(e.filename)
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("xb") as f:
                f.write(z.read(e))  # zipfile verifies CRC


def derive(candidate, historical, reviewed, build, lock, artifact_id, artifact_sha):
    test_id = build.get("test_id")
    if (build.get("schema") != 1 or test_id not in TEST_BRANCHES
            or build.get("engine_branch") != TEST_BRANCHES.get(test_id)
            or build.get("workflow_path") != BUILD_WORKFLOW or build.get("artifact_name") != ENGINE_ARTIFACT
            or not COMMIT.fullmatch(build["engine_commit"]) or type(build["engine_run"]) is not int
            or build["engine_run"] <= 0 or type(artifact_id) is not int or artifact_id <= 0
            or not HEX.fullmatch(artifact_sha)):
        raise ValueError("invalid reviewed candidate identity")
    if test_id in ("Test05","Test06","Test08","Test09","Test10","Test11","Test12","Test13","Test14","Test15","Test16","Test17","Test18") and (type(build.get("artifact_id")) is not int
            or build["artifact_id"] != artifact_id or build.get("artifact_sha256") != artifact_sha):
        raise ValueError(f"{test_id} artifact differs from immutable build pin")
    manifest_bytes = (candidate / "delivery-manifest.json").read_bytes()
    contract_bytes = (candidate / "runtime-contract.json").read_bytes()
    manifest, contract = json.loads(manifest_bytes), json.loads(contract_bytes)
    evidence = read(candidate / SUPPLEMENT)
    if (manifest.get("schema") != 1 or manifest.get("scope") != SCOPE
            or manifest.get("project_commit") != build["engine_commit"]
            or contract.get("project_commit") != build["engine_commit"]
            or manifest.get("source_lock") != lock or contract.get("source_lock") != lock
            or historical["rocm_version"] != lock["toolchain"]["rocm_version"]
            or manifest.get("reviewed_audit") != reviewed["reviewed_artifact"]
            or manifest.get("gpu_test") != "NOT_RUN"
            or evidence.get("delivery_policy") != reviewed
            or evidence.get("reviewed_fingerprints") != reviewed["fingerprints"]):
        raise ValueError("engine/lock/review identity mismatch")
    # Repeat the original reviewed gate, including all dependency, SDK, notice
    # and patch fingerprints. New source changes need a separately pinned policy.
    validate(contract, evidence, manifest["patches"], reviewed)
    if set(manifest["files"]) != EXPECTED - {"delivery-manifest.json"}:
        raise ValueError("unexpected manifest inventory")
    for rel, entry in manifest["files"].items():
        verify((candidate / safe(rel)).read_bytes(), entry)
    policy = dict(historical)
    policy.update(test_id=test_id, artifact_id=artifact_id,
                  artifact_run=build["engine_run"], artifact_sha256=artifact_sha,
                  engine_commit=build["engine_commit"], manifest_sha256=sha(manifest_bytes),
                  contract_sha256=sha(contract_bytes),
                  scope=f"Portable {test_id} experimental diagnostic; reviewed exact dependencies, pinned patches, no GPU validation.")
    return policy


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "candidate", "historical", "reviewed", "build", "lock", "out"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--artifact-id", required=True, type=int)
    p.add_argument("--artifact-sha", required=True)
    a = p.parse_args()
    extract_engine(a.archive, a.artifact_sha, a.candidate)
    policy = derive(a.candidate, read(a.historical), read(a.reviewed), read(a.build),
                    read(a.lock), a.artifact_id, a.artifact_sha)
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(policy, f, indent=2)
        f.write("\n")
    print(f"Reviewed exact {policy['test_id']} candidate policy derived; GPU tests NOT_RUN")


if __name__ == "__main__":
    main()
