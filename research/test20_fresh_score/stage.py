"""Test20. Add the fresh-key route only to exact Test19 sources."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HEADER = "src/models/q4r_fresh_score.hpp"

def apply(raw, plan):
    if hashlib.sha256(raw).hexdigest() != plan["sha"]:
        raise ValueError("unexpected Test19 input " + plan["source"])
    out = raw
    for old, new in plan["edits"]:
        if old == new or out.count(old.encode()) != 1:
            raise ValueError("anchor count for " + old[:54])
        out = out.replace(old.encode(), new.encode())
    inverse = out
    for old, new in reversed(plan["edits"]):
        if inverse.count(new.encode()) != 1:
            raise ValueError("ambiguous inverse")
        inverse = inverse.replace(new.encode(), old.encode())
    if inverse != raw:
        raise ValueError("inverse mismatch")
    return out

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, required=True)
    tree = parser.parse_args().engine.resolve()
    subprocess.run([sys.executable, str(ROOT/"research/mtp_share_gather/stage.py"),
                    "--engine", str(tree)], check=True)
    plan = json.loads((HERE/"patch.json").read_bytes())
    if plan["schema"] != 1 or [p["source"] for p in plan["files"]] != [
            "src/models/qwen4exp.cpp", "ggml/src/ggml-cuda/ggml-cuda.cu"]:
        raise ValueError("source inventory")
    if (tree/HEADER).exists():
        raise ValueError("header collision")
    writes = {p["source"]: apply((tree/p["source"]).read_bytes(), p) for p in plan["files"]}
    writes[HEADER] = (HERE/Path(HEADER).name).read_bytes().replace(b"\r\n", b"\n")
    for path, data in writes.items():
        (tree/path).write_bytes(data)
        print("Q4R_TEST20_STAGE", path, hashlib.sha256(data).hexdigest())

if __name__ == "__main__":
    main()
