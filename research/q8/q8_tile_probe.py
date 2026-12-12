"""Offline, bit-exact Q8_0 tile-codec feasibility probe; not a runtime engine."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import os
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "benchmarks"))
from model_preflight import validated_directories

BLOCK_BYTES = 34
VALUES = 32
# Tile modes: raw, 15-byte palette/4-bit indices, 7 high-nibble palette/3-bit indices.
# Each packed tile has per-32-value uint16 escape offsets (including end).
# 16-byte alignment and uint64 offset table are counted in all comparisons.
RAW, PALETTE4, HIGH3 = range(3)
MAX_BLOCKS = 1024
TILE_OFFSET_BYTES = 8  # per-tensor stream may exceed 4 GiB


def pad16(data):
    return data + bytes((-len(data)) % 16)


def pack_bits(values, width):
    out = bytearray()
    acc = used = 0
    for v in values:
        if not 0 <= v < (1 << width):
            raise ValueError("code outside bit width")
        acc |= v << used
        used += width
        while used >= 8:
            out.append(acc & 255)
            acc >>= 8
            used -= 8
    if used:
        out.append(acc)
    return bytes(out)


def unpack_bits(data, count, width):
    if len(data) != (count * width + 7) // 8:
        raise ValueError("packed length")
    acc = used = i = 0
    out = []
    for _ in range(count):
        while used < width:
            acc |= data[i] << used
            i += 1
            used += 8
        out.append(acc & ((1 << width) - 1))
        acc >>= width
        used -= width
    if acc or i != len(data):
        raise ValueError("nonzero pad bits")
    return out


def split_blocks(raw):
    if not raw or len(raw) % BLOCK_BYTES or len(raw) // BLOCK_BYTES > MAX_BLOCKS:
        raise ValueError("invalid Q8_0 tile size")
    return (b"".join(raw[i:i+2] for i in range(0, len(raw), BLOCK_BYTES)),
            b"".join(raw[i+2:i+BLOCK_BYTES] for i in range(0, len(raw), BLOCK_BYTES)))


def packed_tile(raw, mode):
    scales, q = split_blocks(raw)
    if mode == PALETTE4:
        values, width, n_palette = q, 4, 15
        low = b""
    elif mode == HIGH3:
        values, width, n_palette = [x >> 4 for x in q], 3, 7
        low = pack_bits((x & 15 for x in q), 4)
    else:
        raise ValueError("unsupported codec")
    counts = Counter(values)
    # Stable deterministic palette, including ties and unused entries.
    universe = 256 if mode == PALETTE4 else 16
    palette = sorted(range(universe), key=lambda x: (-counts[x], x))[:n_palette]
    lookup = {v: i for i, v in enumerate(palette)}
    codes, escapes, offsets = [], [], []
    for i, v in enumerate(values):
        if i % VALUES == 0:
            offsets.append(len(escapes))
        code = lookup.get(v, n_palette)
        codes.append(code)
        if code == n_palette:
            escapes.append(v)
    offsets.append(len(escapes))
    tail = bytes(escapes) if mode == PALETTE4 else pack_bits(escapes, 4)
    return pad16(bytes([mode]) + bytes(palette) + scales + low +
                 pack_bits(codes, width) + struct.pack("<" + "H"*len(offsets), *offsets) + tail)


def decode_tile(data, n_blocks):
    if not 1 <= n_blocks <= MAX_BLOCKS or not data or len(data) % 16:
        raise ValueError("invalid encoded tile")
    mode = data[0]
    if mode == RAW:
        end = 1 + n_blocks * BLOCK_BYTES
        raw = data[1:end]
        if len(raw) != n_blocks * BLOCK_BYTES or data != pad16(bytes([RAW]) + raw):
            raise ValueError("invalid raw tile")
        return raw
    if mode not in (PALETTE4, HIGH3):
        raise ValueError("invalid codec mode")
    n, width, n_palette = n_blocks*VALUES, (4 if mode == PALETTE4 else 3), (15 if mode == PALETTE4 else 7)
    cursor = 1
    def take(size):
        nonlocal cursor
        end = cursor + size
        if end > len(data):
            raise ValueError("truncated tile")
        chunk = data[cursor:end]
        cursor = end
        return chunk
    palette = take(n_palette)
    if len(set(palette)) != n_palette or (mode == HIGH3 and any(x > 15 for x in palette)):
        raise ValueError("invalid palette")
    scales = take(n_blocks*2)
    low = unpack_bits(take(n//2), n, 4) if mode == HIGH3 else None
    codes = unpack_bits(take(n*width//8), n, width)
    offsets = struct.unpack("<" + "H"*(n_blocks+1), take(2*(n_blocks+1)))
    if offsets[0] != 0 or offsets[-1] > n:
        raise ValueError("invalid escape offsets")
    escaped = offsets[-1]
    escapes = (take(escaped) if mode == PALETTE4
               else unpack_bits(take((escaped+1)//2), escaped, 4))
    if len(data) != (cursor + 15) & ~15 or any(data[cursor:]):
        raise ValueError("invalid tile padding")
    q = bytearray()
    j = 0
    for i, code in enumerate(codes):
        if i % VALUES == 0 and offsets[i//VALUES] != j:
            raise ValueError("invalid escape prefix")
        if code == n_palette:
            if j >= escaped:
                raise ValueError("escape overflow")
            v = escapes[j]
            j += 1
        else:
            v = palette[code]
        q.append((v << 4) | low[i] if low is not None else v)
    if j != escaped:
        raise ValueError("unused escapes")
    return b"".join(scales[2*i:2*i+2] + q[VALUES*i:VALUES*(i+1)] for i in range(n_blocks))


def encode_tile(raw):
    split_blocks(raw)
    candidates = [pad16(bytes([RAW]) + raw),
                  packed_tile(raw, PALETTE4), packed_tile(raw, HIGH3)]
    result = min(candidates, key=len)
    if decode_tile(result, len(raw)//BLOCK_BYTES) != raw:
        raise AssertionError("bit-exact roundtrip failed")
    return result


def tile_ids(n, limit):
    if n <= limit:
        return range(n)
    if limit == 1:
        return [n//2]
    return [i*(n-1)//(limit-1) for i in range(limit)]


def category(name):
    if "exps" in name or "expert" in name:
        return "experts"
    if "per_layer" in name or "ple_" in name:
        return "ple"
    return "other"


def sample_plan(blocks,tile_blocks,limit):
    """Full-size tiles sampled evenly; partial tail always counted exactly.

    Limit applies to full tiles; at most one extra partial tail is read.
    This avoids treating a partial tail as an average full tile.
    """
    full,tail=divmod(blocks,tile_blocks)
    return full,tail,list(tile_ids(full,limit)) if full else []


def tile_cost_bounds(n_blocks):
    """Deterministic inclusive byte bounds for the existing selected codec.

    For each candidate, include header, scales, code planes, escape-prefix
    offsets, alignment and the uint64 tile offset. Zero escapes are the
    theoretical minimum. The always-available raw mode bounds the maximum.
    These are format bounds, not a distribution or statistical estimate.
    """
    if type(n_blocks) is not int or not 1 <= n_blocks <= MAX_BLOCKS:
        raise ValueError("invalid tile block count")
    align=lambda n:(n+15)&~15
    raw=align(1+BLOCK_BYTES*n_blocks)+TILE_OFFSET_BYTES
    palette=align(1+15+2*n_blocks+16*n_blocks+2*(n_blocks+1))+TILE_OFFSET_BYTES
    high=align(1+7+2*n_blocks+16*n_blocks+12*n_blocks+2*(n_blocks+1))+TILE_OFFSET_BYTES
    return min(raw,palette,high),raw


def bounded_feasibility(known_packed, unsampled_min, unsampled_max, raw_total):
    """Exact integer threshold on complete possible packed-byte interval."""
    if any(type(x) is not int for x in (known_packed,unsampled_min,unsampled_max,raw_total)) or not (
            known_packed>0 and 0<=unsampled_min<=unsampled_max and raw_total>0):
        raise ValueError("invalid cost interval")
    low=known_packed+unsampled_min
    high=known_packed+unsampled_max
    state=("GUARANTEED_CODEC_SAVING_AT_LEAST_10PCT" if 10*high<=9*raw_total else
           "IMPOSSIBLE_CODEC_SAVING_AT_LEAST_10PCT" if 10*low>9*raw_total else
           "UNRESOLVED_FROM_SAMPLES")
    return dict(min_possible_packed_bytes=low,max_possible_packed_bytes=high,
                min_possible_net_saving=float(1-Fraction(high,raw_total)),
                max_possible_net_saving=float(1-Fraction(low,raw_total)),
                ten_percent_codec_state=state)


def analyze(paths, tile_blocks=128, tiles_per_tensor=9):
    if not 1 <= tile_blocks <= MAX_BLOCKS or not 1 <= tiles_per_tensor <= 4096:
        raise ValueError("invalid sampling limits")
    entries,split_state=validated_directories(paths)
    groups=defaultdict(Counter)
    identities=[]
    seen=set()
    def signature(st):
        return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns
    for path,initial,directory in entries:
        identity=hashlib.sha256()
        with path.open("rb") as f:
            if signature(os.fstat(f.fileno()))!=signature(initial):
                raise ValueError("model changed during header inspection")
            while True:
                data=f.read(8*1024**2)
                if not data:
                    break
                identity.update(data)
            identities.append(identity.hexdigest())
            for t in directory["tensors"]:
                if t["name"] in seen:
                    raise ValueError("duplicate tensor across shards")
                seen.add(t["name"])
                if t["type"]!=8:
                    continue
                g=groups[category(t["name"])]
                n=t["q8_bytes"]//BLOCK_BYTES
                full,tail,ids=sample_plan(n,tile_blocks,tiles_per_tensor)
                g["tensor_count"]+=1
                g["total_q8_bytes"]+=t["q8_bytes"]
                g["total_tiles"]+=full+bool(tail)
                # Exactly one terminal offset per tensor.
                g["packed_bytes"]+=TILE_OFFSET_BYTES
                def sample(i,n_blocks):
                    f.seek(t["offset"]+i*tile_blocks*BLOCK_BYTES)
                    raw=f.read(n_blocks*BLOCK_BYTES)
                    if len(raw)!=n_blocks*BLOCK_BYTES:
                        raise ValueError("short Q8 tile read")
                    packed=encode_tile(raw)
                    cost=len(packed)+TILE_OFFSET_BYTES
                    lo,hi=tile_cost_bounds(n_blocks)
                    if not lo<=cost<=hi:
                        raise AssertionError("encoded tile outside proven format bounds")
                    g["sampled_bytes"]+=len(raw)
                    g["sampled_tiles"]+=1
                    g["packed_bytes"]+=cost
                    g["zlib_bytes_reference"]+=len(zlib.compress(raw,6))
                    g[("raw_tiles","palette4_tiles","high3_tiles")[packed[0]]]+=1
                    return cost
                # Weight by the actual number of equal-size full tiles in
                # each tensor; never pool nine samples from a huge expert
                # tensor with nine samples from a tiny tensor as equal mass.
                full_cost=sum(sample(i,tile_blocks) for i in ids)
                estimated=Fraction(full_cost*full,len(ids)) if ids else Fraction(0)
                if tail:
                    estimated+=sample(full,tail)
                    g["exact_tail_tiles"]+=1
                g["estimated_packed_bytes"]+=estimated+TILE_OFFSET_BYTES
                lo,hi=tile_cost_bounds(tile_blocks)
                # Full tiles not sampled are the only unknown costs; the
                # partial tail and per-tensor terminal offset are exact.
                unknown=full-len(ids)
                g["unsampled_full_tiles"]+=unknown
                g["unsampled_min_packed_bytes"]+=unknown*lo
                g["unsampled_max_packed_bytes"]+=unknown*hi
                if len(ids)==full:
                    g["fully_sampled_tensors"]+=1
            if signature(os.fstat(f.fileno()))!=signature(initial):
                raise ValueError("model changed during hash/sample")
    if not groups:
        raise ValueError("no Q8_0 tensors in supplied shards")
    def report(g):
        result={k:v for k,v in g.items() if k!="estimated_packed_bytes"}
        result["sampled_net_saving"]=1-g["packed_bytes"]/g["sampled_bytes"]
        result["zlib_reference_saving"]=1-g["zlib_bytes_reference"]/g["sampled_bytes"]
        result["candidate_above_10pct_sample_gate"]=10*g["packed_bytes"]<=9*g["sampled_bytes"]
        result["sampled_fraction_of_q8_bytes"]=g["sampled_bytes"]/g["total_q8_bytes"]
        estimate=g["estimated_packed_bytes"]
        result["tensor_weighted_estimated_packed_bytes"]=float(estimate)
        result["tensor_weighted_estimated_net_saving"]=float(1-estimate/g["total_q8_bytes"])
        exact=g["sampled_tiles"]==g["total_tiles"]
        result["all_q8_tiles_sampled"]=exact
        result["exact_packed_bytes_if_exhaustive"]=int(estimate) if exact else None
        bounds=bounded_feasibility(g["packed_bytes"],g["unsampled_min_packed_bytes"],
                                   g["unsampled_max_packed_bytes"],g["total_q8_bytes"])
        if not bounds["min_possible_packed_bytes"]<=estimate<=bounds["max_possible_packed_bytes"]:
            raise AssertionError("weighted estimate outside format interval")
        if exact and not bounds["min_possible_packed_bytes"]==bounds["max_possible_packed_bytes"]==estimate:
            raise AssertionError("exhaustive interval must collapse")
        result["deterministic_codec_bounds"]=bounds
        # Both views must meet the feasibility threshold. This does not
        # constitute a statistical bound, full model ratio or promotion.
        result["candidate_above_10pct_dual_feasibility_gate"]=(
            result["candidate_above_10pct_sample_gate"] and
            10*estimate<=9*g["total_q8_bytes"])
        return result
    total=Counter()
    for g in groups.values():
        total.update(g)  # unlike Counter addition, retains zero/negative keys
    return {"schema":2,"state":"OFFLINE_CODEC_FEASIBILITY_ONLY",
            "model_sha256":identities,"declared_shard_coverage":split_state,
            "tile_blocks":tile_blocks,"tiles_per_tensor":tiles_per_tensor,
            "aggregate":report(total),"groups":{k:report(v) for k,v in sorted(groups.items())},
            "limitations":["No GPU decoder or speed measurement","Sampling is not routing-weighted",
                           "Full-tile samples per tensor plus at most one exact partial tail",
                           "Tensor-weighted point estimate, not confidence interval or guaranteed saving",
                           "Deterministic codec bounds use zero-escape theoretical minimum and raw-mode maximum for unsampled tiles; no statistical assumption",
                           "Codec-only threshold bounds exclude additional runtime metadata and do not imply routing-weighted or full model saving",
                           "Declared shard completeness is not tensor authenticity; stat checks are not a concurrent-write proof",
                           "No estimate for non-Q8 tensors","Zlib ratio is a CPU reference, not a GPU codec",
                           "Offset/alignment costs included; additional runtime metadata may reduce saving",
                           "10% dual feasibility gate is a research filter, not runtime activation"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, nargs="+", required=True, help="all model shards, local only")
    p.add_argument("--tile-blocks", type=int, default=128)
    p.add_argument("--tiles-per-tensor", type=int, default=9)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    result = analyze(a.model,a.tile_blocks,a.tiles_per_tensor)
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
    print(result["state"])


if __name__ == "__main__":
    main()
