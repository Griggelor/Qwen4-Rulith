"""Collect audit-only licensing evidence for the pinned native HIP build."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath

# These additional upstream texts are not in the original eight-file package.
# UI-only and Python-only licenses are deliberately not treated as linked-code evidence.
EXTRA = (
    "licenses/LICENSE-jsonhpp",
    "vendor/cpp-httplib/LICENSE",
    "vendor/hash/rotate-bits/LICENSE.md",
    "vendor/hash/sha256/LICENSE",
    "vendor/hash/xxhash/LICENSE",
)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def safe_join(root, relative):
    p = PurePosixPath(relative)
    if p.is_absolute() or p.as_posix() != relative or not p.parts or any(
            x in (".", "..") or "\\" in x or ":" in x for x in p.parts):
        raise ValueError("invalid evidence path")
    path = root.joinpath(*p.parts)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("evidence path escapes root")
    return path


def collect(tree, site, inventory):
    if inventory.get("schema") != 1:
        raise ValueError("unsupported inventory schema")
    upstream = {}
    for rel in EXTRA:
        p = safe_join(tree, rel)
        if not p.is_file():
            raise FileNotFoundError(rel)
        upstream[rel] = {"sha256": sha(p), "text": p.read_text(encoding="utf-8-sig")}
    sdk = {}
    for rel, entry in sorted(inventory["sdk_license_candidates"].items()):
        p = safe_join(site, rel)
        if not p.is_file() or sha(p) != entry["sha256"]:
            raise ValueError("SDK notice missing or changed: " + rel)
        # Some wheel notice files may be large or non-text. Keep these
        # explicitly unresolved, not silently omit them from review.
        if p.stat().st_size > 2_000_000:
            sdk[rel] = {"sha256": entry["sha256"], "state": "TOO_LARGE"}
            continue
        try:
            content = p.read_text(encoding="utf-8-sig")
        except UnicodeError:
            sdk[rel] = {"sha256": entry["sha256"], "state": "NON_UTF8"}
            continue
        sdk[rel] = {"sha256": entry["sha256"], "state": "TEXT", "text": content}
    return {"schema": 1, "state": "EVIDENCE_ONLY_NOT_LICENSE_CLEARANCE",
            "source_lock": inventory["source_lock"], "project_commit": inventory["project_commit"],
            "upstream_additional_notices": upstream, "sdk_notice_candidates": sdk,
            "sdk_packages": inventory["sdk_packages"],
            "limitations": ["Presence of notice is not proof of applicable distribution terms",
                            "Static/device-bitcode link provenance requires separate review",
                            "No binary payload", "No GPU execution"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--inventory", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    evidence = collect(a.root / "src/llama.cpp",
                       a.root / "toolchain/rocm-venv/Lib/site-packages",
                       json.loads(a.inventory.read_text(encoding="utf-8")))
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)
        f.write("\n")
    print("License evidence collected; redistribution remains pending")


if __name__ == "__main__":
    main()
