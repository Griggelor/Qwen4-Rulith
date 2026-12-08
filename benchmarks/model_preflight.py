"""Read-only, bounded GGUF header gate for the pinned Qwen4 Q8 diagnostic."""
import argparse
import json
import struct
from pathlib import Path

ARCH = "qwen4exp"
KEYS = {"general.architecture", "general.file_type", "qwen4exp.block_count",
        "qwen4exp.nextn_predict_layers", "qwen4exp.embedding_length",
        "qwen4exp.attention.head_count", "qwen4exp.attention.head_count_kv"}
FORMATS = {0:"B", 1:"b", 2:"H", 3:"h", 4:"I", 5:"i", 6:"f", 7:"?",
           10:"Q", 11:"q", 12:"d"}


def metadata(path):
    # Only metadata; skip tokenizer arrays and never read tensor payload.
    # Limit work and reject truncated seeks, unknown types and malformed counts.
    with path.open("rb") as f:
        size = path.stat().st_size
        def exact(n):
            if n < 0 or f.tell() + n > size or f.tell() + n > 512 * 1024**2:
                raise ValueError("invalid or oversized GGUF metadata")
            b = f.read(n)
            if len(b) != n:
                raise ValueError("truncated GGUF metadata")
            return b
        def skip(n):
            if n < 0 or f.tell() + n > size or f.tell() + n > 512 * 1024**2:
                raise ValueError("invalid or oversized GGUF metadata")
            f.seek(n, 1)
        def number(fmt):
            return struct.unpack("<" + fmt, exact(struct.calcsize("<" + fmt)))[0]
        def string(keep):
            n = number("Q")
            if n > 16 * 1024**2:
                raise ValueError("oversized GGUF string")
            if keep:
                return exact(n).decode("utf-8")
            skip(n)
        def value(kind, keep=False):
            if kind in FORMATS:
                if keep:
                    return number(FORMATS[kind])
                skip(struct.calcsize("<" + FORMATS[kind]))
            elif kind == 8:
                return string(keep)
            elif kind == 9:
                item, count = number("I"), number("Q")
                if keep or count > 10_000_000:
                    raise ValueError("unsupported GGUF selected field or array count")
                if item in FORMATS:
                    skip(count * struct.calcsize("<" + FORMATS[item]))
                elif item == 8:
                    for _ in range(count):
                        string(False)
                else:
                    raise ValueError("unsupported GGUF array type")
            else:
                raise ValueError("unknown GGUF value type")
        if exact(4) != b"GGUF" or number("I") not in (2,3):
            raise ValueError("unsupported GGUF header")
        tensors, count = number("Q"), number("Q")
        if not 0 < tensors <= 100_000 or count > 100_000:
            raise ValueError("invalid GGUF header counts")
        result = {}
        for _ in range(count):
            key = string(True)
            kind = number("I")
            keep = key in KEYS
            v = value(kind, keep)
            if keep:
                if key in result:
                    raise ValueError("duplicate GGUF compatibility field")
                result[key] = v
        return result


def check(meta, head=False):
    if meta.get("general.architecture") != ARCH:
        raise ValueError("not the pinned Rulith qwen4exp architecture")
    if type(meta.get("general.file_type")) is not int or meta["general.file_type"] != 7:
        raise ValueError("GGUF header does not declare MOSTLY_Q8_0")
    prefix = ARCH + "."
    layers = meta.get(prefix + "block_count")
    nextn = meta.get(prefix + "nextn_predict_layers", 0)
    if type(layers) is not int or type(nextn) is not int or not 0 <= nextn < layers:
        raise ValueError("invalid Qwen4 layer counts")
    shape = (layers - nextn, meta.get(prefix+"embedding_length"),
             meta.get(prefix+"attention.head_count"), meta.get(prefix+"attention.head_count_kv"))
    if any(type(x) is not int for x in shape) or shape != (40,2048,16,2):
        raise ValueError("not the pinned Qwen4-35B-A3B family")
    if head and nextn < 1:
        raise ValueError("MTP file does not declare appended prediction layers")
    return {"architecture": ARCH, "file_type": 7, "trunk_layers": shape[0],
            "embedding_length": shape[1], "attention_heads": shape[2],
            "kv_heads": shape[3], "nextn_layers": nextn}


def preflight(model, head=None):
    if head is not None and model.samefile(head):
        raise ValueError("MTP sidecar must be a separate file")
    return {"schema": 1, "state": "HEADER_MATCH_ONLY",
            "model": check(metadata(model)),
            "head": check(metadata(head), head=True) if head is not None else None,
            "limitations": ["First-shard metadata only, not full tensor validation",
                            "Header declaration does not prove weight precision or revision",
                            "MTP tensor completeness and runtime compatibility require actual load",
                            "No GPU execution; exact file hashes captured separately"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--head", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    result = preflight(args.model, args.head)
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(result["state"])


if __name__ == "__main__":
    main()
