"""Create a local engine-only candidate and check existing runtime dependencies."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path, PurePosixPath

ENGINE = tuple("bin/hip/" + n for n in (
    "llama-server.exe", "llama-server-impl.dll", "llama-common.dll", "llama.dll",
    "mtmd.dll", "ggml.dll", "ggml-base.dll", "ggml-cpu.dll", "ggml-hip.dll"))
LICENSES = tuple("licenses/" + n for n in (
    "NOTICE-Rulith.md", "LICENSE-Rulith", "LICENSE-llama.cpp", "LICENSE-hipfire-APACHE",
    "NOTICE-hipfire", "LICENSE-exllamav3", "LICENSE-crucible-APACHE", "NOTICE-crucible"))
PAYLOAD = frozenset(ENGINE + LICENSES)


def checked_path(root, name):
    p = PurePosixPath(name)
    if (p.is_absolute() or p.as_posix() != name or not p.parts
            or any(part in (".", "..") or not re.fullmatch(r"[A-Za-z0-9_.+-]+", part)
                   or part.endswith(".") for part in p.parts)):
        raise ValueError("unsafe inventory path: " + name)
    target = root.joinpath(*p.parts)
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError("path escapes root: " + name)
    return target


def check_file(root, name, entry):
    p = checked_path(root, name)
    digest = entry.get("sha256")
    size = entry.get("bytes")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("invalid digest: " + name)
    if type(size) is not int or size < 0:
        raise ValueError("invalid size: " + name)
    if not p.is_file():
        return "MISSING"
    if p.stat().st_size != size:
        return "SIZE_MISMATCH"
    with p.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    return "MATCH" if actual == digest else "HASH_MISMATCH"


def make_contract(inventory):
    if (inventory.get("schema") != 1 or inventory.get("state") not in
            ("STAGED_NOT_RELEASED", "STAGED_AUDIT_ONLY") or inventory.get("problems") != []):
        raise ValueError("complete successful staging inventory required")
    files = inventory["files"]
    if not PAYLOAD.issubset(files):
        raise ValueError("required engine or notice missing")
    if any(files[n]["origin"] != "engine" for n in ENGINE):
        raise ValueError("unexpected engine origin")
    if any(files[n]["origin"] != "upstream notice" for n in LICENSES):
        raise ValueError("unexpected notice origin")
    dependencies = {n: v for n, v in files.items() if n not in PAYLOAD}
    if (not dependencies or any(not n.startswith(("bin/hip/", "bin/.kpack/")) for n in dependencies)
            or any(n.lower() in {p.lower() for p in PAYLOAD} for n in dependencies)):
        raise ValueError("unexpected dependency inventory")
    if not set(inventory.get("nonredistributable_files", [])).issubset(dependencies):
        raise ValueError("restricted file in engine payload")
    return {"schema": 1, "state": "ENGINE_CANDIDATE_LOCAL_ONLY", "redistribution": "PENDING_REVIEW",
            "project_commit": inventory["project_commit"], "source_lock": inventory["source_lock"],
            "payload": {n: files[n] for n in sorted(PAYLOAD)},
            "local_dependencies": dependencies, "external_imports": inventory["external_imports"],
            "limitations": ["Exact hash match is not an ABI or GPU smoke test",
                            "Different hashes require separate compatibility evidence",
                            "No third-party runtime files supplied by this candidate",
                            "No binary publication authorized"]}


def create_candidate(staged, output, report, inventory):
    staged, output, report = staged.resolve(), output.resolve(), report.resolve()
    if (output.exists() or report.exists() or output == staged or output in staged.parents
            or staged in output.parents or output in report.parents or report in output.parents
            or report == staged or staged in report.parents or report in staged.parents):
        raise ValueError("use separate new output and contract paths")
    contract = make_contract(inventory)
    for group in ("payload", "local_dependencies"):
        for name, entry in contract[group].items():
            if check_file(staged, name, entry) != "MATCH":
                raise ValueError("staged file differs from inventory: " + name)
    output.mkdir(parents=True)
    for name in contract["payload"]:
        dest = checked_path(output, name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(checked_path(staged, name), dest)
        if check_file(output, name, contract["payload"][name]) != "MATCH":
            raise ValueError("candidate copy mismatch: " + name)
    content = json.dumps(contract, indent=2, sort_keys=True) + "\n"
    (output / "runtime-contract.json").write_text(content, encoding="utf-8")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(content, encoding="utf-8")
    return contract


def verify_runtime(root, contract):
    if not root.is_dir():
        raise ValueError("existing runtime root must be a directory")
    if (contract.get("schema") != 1 or contract.get("state") != "ENGINE_CANDIDATE_LOCAL_ONLY"
            or not contract.get("local_dependencies")):
        raise ValueError("unsupported or empty runtime contract")
    results = {name: check_file(root, name, entry)
               for name, entry in contract["local_dependencies"].items()}
    return {"state": "EXACT_DEPENDENCY_MATCH" if all(v == "MATCH" for v in results.values())
            else "DEPENDENCY_MISMATCH", "files": results, "gpu_test": "NOT_RUN",
            "external_imports": contract["external_imports"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    create = sub.add_parser("create")
    for name in ("staged", "inventory", "output", "report"):
        create.add_argument("--" + name, type=Path, required=True)
    verify = sub.add_parser("verify")
    for name in ("runtime", "contract"):
        verify.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    if a.action == "create":
        create_candidate(a.staged, a.output, a.report, json.loads(a.inventory.read_text(encoding="utf-8")))
        print("Engine-only candidate prepared locally; binary publication not authorized")
    else:
        result = verify_runtime(a.runtime, json.loads(a.contract.read_text(encoding="utf-8")))
        print(json.dumps(result, indent=2))
        return 0 if result["state"] == "EXACT_DEPENDENCY_MATCH" else 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
