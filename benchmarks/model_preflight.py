"""Read-only, bounded GGUF header gate for the pinned Qwen4 Q8 diagnostic."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

ARCH = "qwen4exp"
KEYS = {"general.architecture", "general.file_type", "qwen4exp.block_count",
        "qwen4exp.nextn_predict_layers", "qwen4exp.embedding_length",
        "qwen4exp.attention.head_count", "qwen4exp.attention.head_count_kv",
        "dflash.block_count", "dflash.embedding_length", "dflash.attention.head_count",
        "dflash.attention.head_count_kv", "dflash.block_size", "dflash.selector_rank",
        "dflash.selector_top_k", "dflash.target_layers", "dflash.target_feature",
        "dflash.attention.causal", "tokenizer.ggml.mask_token_id"}
VOCAB_KEYS = {"tokenizer.ggml.tokens", "tokenizer.ggml.merges"}
# Gufo model card, 2026-12-08; no automatic download or conversion.
DFLASH_SHA = {15:"a03cca1d7211e663fd032689fe8c128c7d7e8cb47f19632747875fa75cee0cac",
              32:"f06ee2892f8fb7c7124eb8487c1c36a7739dce41fb295cc6e29f3fe4941b7d5b"}
FORMATS = {0:"B", 1:"b", 2:"H", 3:"h", 4:"I", 5:"i", 6:"f", 7:"?",
           10:"Q", 11:"q", 12:"d"}


def metadata(path, tokenizer_hashes=False, tensor_directory=False):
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
        def value(kind, keep=False, hash_strings=False):
            if kind in FORMATS:
                if keep:
                    return number(FORMATS[kind])
                skip(struct.calcsize("<" + FORMATS[kind]))
            elif kind == 8:
                return string(keep)
            elif kind == 9:
                item, count = number("I"), number("Q")
                if count > 10_000_000:
                    raise ValueError("unsupported GGUF array count")
                if hash_strings:
                    if item != 8:
                        raise ValueError("tokenizer array must contain strings")
                    h = hashlib.sha256(struct.pack("<IQ", item, count))
                    for _ in range(count):
                        n = number("Q")
                        if n > 16 * 1024**2:
                            raise ValueError("oversized tokenizer string")
                        h.update(struct.pack("<Q", n))
                        h.update(exact(n))
                    return {"count": count, "sha256": h.hexdigest()}
                if keep:
                    if item not in (0,1,2,3,4,5,10,11) or count > 64:
                        raise ValueError("unsupported selected GGUF array")
                    return [number(FORMATS[item]) for _ in range(count)]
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
        if not 0 <= tensors <= 100_000 or (tensors == 0 and not tensor_directory) or count > 100_000:
            raise ValueError("invalid GGUF header counts")
        result = {}
        for _ in range(count):
            key = string(True)
            kind = number("I")
            hash_strings = tokenizer_hashes and key in VOCAB_KEYS
            if hash_strings and kind != 9:
                raise ValueError("tokenizer field must be an array")
            keep = key in KEYS or hash_strings or (tensor_directory and key in {"general.alignment", "split.no", "split.count", "split.tensors.count"})
            v = value(kind, keep, hash_strings)
            if keep:
                if key in result:
                    raise ValueError("duplicate GGUF compatibility field")
                result[key] = v
        if not tensor_directory:
            return result
        if tensors == 0 and not (result.get("split.no") == 0 and type(result.get("split.count")) is int and result["split.count"] > 1):
            raise ValueError("empty tensor directory outside metadata-only first shard")
        alignment = result.get("general.alignment", 32)
        if type(alignment) is not int or not 1 <= alignment <= 4096 or alignment & (alignment - 1):
            raise ValueError("invalid GGUF alignment")
        directory = []
        names = set()
        for _ in range(tensors):
            name = string(True)
            ndim = number("I")
            if not name or name in names or not 1 <= ndim <= 4:
                raise ValueError("invalid or duplicate GGUF tensor")
            names.add(name)
            dims = [number("Q") for _ in range(ndim)]
            if any(not 0 < d <= 2**40 for d in dims):
                raise ValueError("invalid GGUF tensor dimension")
            kind, offset = number("I"), number("Q")
            if offset % alignment:
                raise ValueError("unaligned GGUF tensor")
            directory.append({"name": name, "dims": dims, "type": kind, "offset": offset})
        data_start = (f.tell() + alignment - 1) & ~(alignment - 1)
        directory.sort(key=lambda t: t["offset"])
        for i, t in enumerate(directory):
            end = (data_start + directory[i+1]["offset"]) if i+1 < len(directory) else size
            t["offset"] += data_start
            if not data_start <= t["offset"] < end <= size:
                raise ValueError("overlapping or truncated GGUF tensor directory")
            t["extent"] = end - t["offset"]
            if t["type"] == 8:  # GGML_TYPE_Q8_0: 32 int8 + binary16 scale
                if t["dims"][0] % 32:
                    raise ValueError("unaligned Q8_0 row")
                blocks = 1
                for d in t["dims"]:
                    blocks *= d
                t["q8_bytes"] = blocks // 32 * 34
                if t["q8_bytes"] > t["extent"]:
                    raise ValueError("truncated or overlapping Q8_0 tensor")
        return {"metadata": result, "tensors": directory}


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


def validated_directories(paths):
    """Verify declared split completeness, not arbitrary supplied shard subsets."""
    if not paths or len({p.resolve() for p in paths}) != len(paths):
        raise ValueError("empty or duplicate model shard")
    entries=[]
    identities=set()
    names=set()
    for path in paths:
        st=path.stat()
        key=(st.st_dev,st.st_ino)
        if st.st_ino and key in identities:
            raise ValueError("duplicate physical model shard")
        if st.st_ino:
            identities.add(key)
        directory=metadata(path,tensor_directory=True)
        for tensor in directory["tensors"]:
            if tensor["name"] in names:
                raise ValueError("duplicate tensor across shards")
            names.add(tensor["name"])
        entries.append((path,st,directory))
    keys=("split.no","split.count","split.tensors.count")
    flags=[any(k in e[2]["metadata"] for k in keys) for e in entries]
    if not any(flags):
        if len(entries)!=1:
            raise ValueError("multiple files without split metadata")
        check(entries[0][2]["metadata"])
        return entries,"UNSPLIT_HEADER"
    rows=[]
    for _,_,d in entries:
        m=d["metadata"]
        values=tuple(m.get(k) for k in keys)
        if any(type(v) is not int for v in values):
            raise ValueError("incomplete or invalid split metadata")
        rows.append(values)
    count,total=rows[0][1:]
    # Pinned gguf-split merge preserves split.no and total but writes count=0.
    if rows==[(0,0,len(entries[0][2]["tensors"]))]:
        check(entries[0][2]["metadata"])
        return entries,"MERGED_UNSPLIT_HEADER"
    if not 1<=count<=65535 or count!=len(entries) or total<1:
        raise ValueError("incomplete split set")
    if any(row[1:]!=(count,total) for row in rows) or {r[0] for r in rows}!=set(range(count)):
        raise ValueError("duplicate, missing or inconsistent split identity")
    if sum(len(e[2]["tensors"]) for e in entries)!=total:
        raise ValueError("split tensor count mismatch")
    ordered=[e for _,e in sorted(zip(rows,entries),key=lambda pair:pair[0][0])]
    first=ordered[0][2]["metadata"]
    check(first)
    # Pinned writer copies complete model metadata to the first split only.
    # Later shards may repeat fields, but missing model metadata is normal.
    for _,_,directory in ordered[1:]:
        for key,val in directory["metadata"].items():
            if key in keys or key=="general.alignment":
                continue
            if key in first and (type(val) is not type(first[key]) or val!=first[key]):
                raise ValueError("model family metadata differs across shards")
            if key not in first and key.startswith(("qwen4exp.","general.architecture","general.file_type")):
                raise ValueError("unexpected model family metadata in secondary shard")
    return ordered,"DECLARED_SPLIT_SET_COMPLETE"


def check_dflash(meta, target_meta):
    if meta.get("general.architecture") != "dflash":
        raise ValueError("not a DFlash drafter")
    ftype = meta.get("general.file_type")
    if type(ftype) is not int or ftype not in DFLASH_SHA:
        raise ValueError("expected reviewed Gufo Q4_K_M or BF16 drafter")
    expected = {"dflash.block_count":5, "dflash.embedding_length":2048,
                "dflash.attention.head_count":16, "dflash.attention.head_count_kv":2,
                "dflash.block_size":8, "dflash.selector_rank":256,
                "dflash.selector_top_k":16, "dflash.target_layers":[20,24,28,32,36],
                "dflash.target_feature":"hc_mixed", "dflash.attention.causal":True,
                "tokenizer.ggml.mask_token_id":248077}
    for key, value in expected.items():
        if type(meta.get(key)) is not type(value) or meta[key] != value:
            raise ValueError("DFlash2 header mismatch: " + key)
    tokens = meta.get("tokenizer.ggml.tokens")
    if not isinstance(tokens, dict) or tokens.get("count", 0) <= 248077:
        raise ValueError("missing or too small DFlash2 vocabulary")
    if tokens != target_meta.get("tokenizer.ggml.tokens"):
        raise ValueError("DFlash2 and target token strings differ")
    if meta.get("tokenizer.ggml.merges") != target_meta.get("tokenizer.ggml.merges"):
        raise ValueError("DFlash2 and target tokenizer merges differ")
    return {"architecture":"dflash", "file_type":ftype, "expected_sha256":DFLASH_SHA[ftype],
            "feature":"hc_mixed", "target_layers":expected["dflash.target_layers"],
            "block_size":8, "selector_rank":256, "selector_top_k":16,
            "causal":True, "vocabulary":tokens, "merges":meta.get("tokenizer.ggml.merges")}


def preflight(model, head=None, dflash_head=None):
    if head is not None and model.samefile(head):
        raise ValueError("MTP sidecar must be a separate file")
    if dflash_head is not None and (model.samefile(dflash_head) or (head is not None and head.samefile(dflash_head))):
        raise ValueError("DFlash2 must be a distinct drafter file")
    model_meta = metadata(model, tokenizer_hashes=dflash_head is not None)
    return {"schema": 1, "state": "HEADER_MATCH_ONLY",
            "model": check(model_meta),
            "head": check(metadata(head), head=True) if head is not None else None,
            "dflash_head": check_dflash(metadata(dflash_head, tokenizer_hashes=True), model_meta) if dflash_head else None,
            "limitations": ["First-shard metadata only, not full tensor validation",
                            "Header declaration does not prove weight precision or revision",
                            "MTP tensor completeness and runtime compatibility require actual load",
                            "No GPU execution; exact file hashes captured separately"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--head", type=Path)
    p.add_argument("--dflash-head", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    result = preflight(args.model, args.head, args.dflash_head)
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(result["state"])


if __name__ == "__main__":
    main()
