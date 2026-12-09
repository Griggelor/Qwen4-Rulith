"""Apply a pinned, exact-anchor instrumentation patch after upstream replay."""
import argparse
import hashlib
import json
from pathlib import Path


ALLOWED_SOURCES = frozenset(("src/models/qwen4exp.cpp", "ggml/src/ggml-cuda/fattn.cu", "tools/server/server-context.cpp", "common/speculative.cpp", "src/llama-cparams.h", "src/llama-context.h", "src/llama-context.cpp", "src/llama-ext.h", "src/llama-graph.h", "src/models/dflash.cpp", "src/llama-hparams.h", "src/llama-model.cpp", "src/llama-memory-hybrid-idx.cpp", "common/speculative.h", "tools/server/CMakeLists.txt", "ggml/src/ggml-cuda/mmq.cuh", "ggml/src/ggml-cuda/mmvq.cu", "ggml/src/ggml-cuda/idx-relu-sum.cu", "ggml/src/ggml-cuda/idx-relu-sum.cuh", "ggml/src/ggml-cuda/ggml-cuda.cu", "src/llama-lazy-reader.h", "tools/server/server.cpp", "ggml/src/ggml-cuda/top-k.cu"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def transform(data, spec):
    if spec["schema"] != 1 or spec["source"] not in ALLOWED_SOURCES:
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
    if spec["source"] not in ALLOWED_SOURCES:
        raise ValueError("unexpected source path")
    target = a.tree / spec["source"]
    data = target.read_bytes()
    patched = transform(data, spec)
    if a.report.exists():
        raise FileExistsError("report must be new")
    target.write_bytes(patched)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps({"schema": 1, "source": spec["source"],
                                   "before_sha256": digest(data), "after_sha256": digest(patched),
                                   "spec_sha256": digest(raw), "edit_count": len(spec["edits"]),
                                   "kind": "model-scoped default performance profile" if spec["source"] == "tools/server/server.cpp" else "opt-in server/MTP optimization" if spec["source"] in ("tools/server/server-context.cpp", "common/speculative.cpp", "tools/server/CMakeLists.txt", "ggml/src/ggml-cuda/mmq.cuh", "ggml/src/ggml-cuda/mmvq.cu", "ggml/src/ggml-cuda/idx-relu-sum.cu", "ggml/src/ggml-cuda/idx-relu-sum.cuh", "ggml/src/ggml-cuda/ggml-cuda.cu", "src/llama-lazy-reader.h") else "graph or host dispatch diagnostics only"}, indent=2), encoding="utf-8")
    print("Q4R trace patch applied; report generated")


if __name__ == "__main__":
    main()
