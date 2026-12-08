"""Apply a pinned, exact-anchor instrumentation patch after upstream replay."""
import argparse
import hashlib
import json
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def transform(data, spec):
    if spec["schema"] != 1 or spec["source"] != "src/models/qwen4exp.cpp":
        raise ValueError("unsupported patch specification")
    if digest(data) != spec["baseline_sha256"]:
        raise ValueError("baseline source digest mismatch")
    result = data
    for edit in spec["edits"]:
        before, after = edit["before"].encode("utf-8"), edit["after"].encode("utf-8")
        if not before or before == after or result.count(before) != 1:
            raise ValueError("missing/ambiguous patch anchor")
        result = result.replace(before, after, 1)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tree", required=True, type=Path)
    p.add_argument("--spec", required=True, type=Path)
    p.add_argument("--report", required=True, type=Path)
    a = p.parse_args()
    raw = a.spec.read_bytes()
    spec = json.loads(raw)
    target = a.tree / spec["source"]
    if spec["source"] != "src/models/qwen4exp.cpp":
        raise ValueError("unexpected source path")
    data = target.read_bytes()
    patched = transform(data, spec)
    if a.report.exists():
        raise FileExistsError("report must be new")
    target.write_bytes(patched)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps({"schema": 1, "source": spec["source"],
                                   "before_sha256": digest(data), "after_sha256": digest(patched),
                                   "spec_sha256": digest(raw), "edit_count": len(spec["edits"]),
                                   "kind": "graph construction diagnostics only"}, indent=2), encoding="utf-8")
    print("Q4R graph trace patch applied; report generated")


if __name__ == "__main__":
    main()
