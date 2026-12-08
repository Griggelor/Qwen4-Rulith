"""Fail before expensive HIP compilation on any reviewed patch evidence drift."""
import argparse
import hashlib
import json
from pathlib import Path

SPECS = {"patch.json":"graph_trace.json", "backend-patch.json":"backend_trace.json",
         "single-adapt-patch.json":"single_adapt.json", "mtp-history-patch.json":"mtp_history.json"}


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
