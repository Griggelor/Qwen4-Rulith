"""Numerical reference for the pinned 5-layer geometry. CPU, Python floats, no live model."""
from collections import deque
from dataclasses import dataclass
from itertools import chain
import math

from preflight import metadata, r6, require

CFG = metadata()["CONFIG"]
H, D, KV = 3072, 128, 1024
N, TOP, RANK, VOCAB = 16, 32, 256, 262144
LIMIT = CFG["max_position_embeddings"]
MASK = CFG["dflash_config"]["mask_token_id"]
SOURCES = ((1, "mixer_norm"), (11, "mixer_norm"), (20, "mixer_norm"),
           (30, "mixer_norm"), ("readout", "final_norm"))


def check_vector(x, width):
    require(len(x) == width and all(map(math.isfinite, x)), "invalid vector")


def token(x):
    require(type(x) is int and 0 <= x < VOCAB, "invalid target id")
    return x


def rms(x, weight):
    check_vector(x, len(weight))
    scale = 1 / math.sqrt(math.fsum(a * a for a in x) / len(x) + CFG["rms_norm_eps"])
    return tuple(a * scale * b for a, b in zip(x, weight))


def norm_rope(row, norm, layer, position):
    require(len(row) in (H, KV) and len(norm) == D and 0 <= layer < 5
            and 0 <= position < LIMIT, "bad head geometry")
    out = []
    # Qwen-style split-half pairing. V never passes through this operation.
    angles = [position * CFG["rope_theta"] ** (-2 * i / D) for i in range(D // 2)]
    rot = [(math.cos(a), math.sin(a)) for a in angles]
    for base in range(0, len(row), D):
        head = list(rms(row[base:base+D], norm))
        if layer not in CFG["no_rope_layers"]:
            for i, (c, s) in enumerate(rot):
                j = i + D // 2
                head[i], head[j] = head[i] * c - head[j] * s, head[i] * s + head[j] * c
        out.extend(head)
    return tuple(out)


@dataclass(frozen=True)
class Pair:
    k: tuple
    v: tuple

    def __post_init__(self):
        for row in (self.k, self.v):
            require(isinstance(row, tuple), "mutable KV")
            check_vector(row, KV)


def project_kv(w, x, layer, pos):
    p = f"layers.{layer}.self_attn."
    k = norm_rope(w.mul(p+"k_proj.weight", x), w.get(p+"k_norm.weight"), layer, pos)
    return Pair(k, w.mul(p+"v_proj.weight", x))


def inject(w, features, pos):
    check_vector(features, 5*H)
    x = rms(w.mul("fc.weight", features), w.get("hidden_norm.weight"))
    return tuple(project_kv(w, x, layer, pos) for layer in range(5))


@dataclass(frozen=True)
class Frame:
    owner: str
    epoch: int
    position: int
    modality: str
    features: tuple


def capture(owner, epoch, start, modalities, taps):
    """One ubatch of full post-mix readouts. Missing tail rows cannot be inferred."""
    require(owner and type(epoch) is int and epoch > 0 and type(start) is int and
            0 <= start < start + len(modalities) <= LIMIT, "bad batch")
    require(set(taps) == set(SOURCES) and all(len(rows) == len(modalities)
            for rows in taps.values()), "invalid sources or clipped final layer")
    frames = []
    for i, kind in enumerate(modalities):
        require(kind in ("text", "image"), "unknown modality")
        rows = [taps[key][i] for key in SOURCES]
        for row in rows:
            check_vector(row, H)
        frames.append(Frame(owner, epoch, start+i, kind, tuple(chain.from_iterable(rows))))
    return frames


@dataclass(frozen=True)
class Readout:
    owner: str
    epoch: int
    position: int
    source: tuple
    values: tuple


def collect(owner, epoch, start, modalities, events):
    """Align out-of-order callback data by source and absolute position."""
    by_source = {key: [None] * len(modalities) for key in SOURCES}
    for item in events:
        index = item.position - start
        require((item.owner, item.epoch) == (owner, epoch) and type(item.position) is int
                and 0 <= index < len(modalities) and item.source in by_source
                and by_source[item.source][index] is None, "foreign or duplicate callback")
        check_vector(item.values, H)
        by_source[item.source][index] = tuple(item.values)
    require(all(x is not None for rows in by_source.values() for x in rows), "missing callback")
    return capture(owner, epoch, start, modalities, by_source)


class Cache:
    """Stage only projected target KV. Synthetic noise rows never enter this history."""
    def __init__(self, owner, capped=False):
        self.owner = owner
        self.windows = (4096,) * 4 + (16384 if capped else None,)
        self.rings = tuple(deque(maxlen=w) for w in self.windows)
        self.pending = []
        self.end, self.epoch = 0, 1

    def stage(self, frame, w):
        try:
            require((frame.owner, frame.epoch) == (self.owner, self.epoch) and
                    frame.position == self.end + len(self.pending) and len(self.pending) < N
                    and frame.modality in ("image", "text"), "foreign or stale capture")
            self._append(frame.position, inject(w, frame.features, frame.position))
        except Exception:
            self.pending.clear()
            raise

    def _append(self, pos, kv):
        require(pos == self.end + len(self.pending) and pos < LIMIT and len(self.pending) < N
                and len(kv) == 5 and all(isinstance(item, Pair) for item in kv), "KV order")
        self.pending.append((pos, tuple(kv)))

    def resolve(self, accepted):
        pending, self.pending = self.pending, []
        require(type(accepted) is int and 0 <= accepted <= len(pending), "bad prefix")
        for pos, items in pending[:accepted]:
            for ring, pair in zip(self.rings, items):
                ring.append((pos, pair))
        self.end += accepted

    def ready(self, owner, epoch, end, exact=True):
        if (self.pending or (owner, epoch, end) != (self.owner, self.epoch, self.end)
                or not end or exact and self.windows[-1] and end > self.windows[-1]):
            return False
        for ring, w in zip(self.rings, self.windows):
            lo = max(0, end - w) if w else 0
            if len(ring) != end - lo or any(p != i for i, (p, _) in enumerate(ring, lo)):
                return False
        return True

    def restore(self, end):
        require(type(end) is int and 0 <= end <= self.end, "invalid restore")
        self.epoch += 1
        self.pending.clear()
        for ring in self.rings:
            while ring and ring[-1][0] >= end:
                ring.pop()
        self.end = end
        if end and not self.ready(self.owner, self.epoch, end):
            for ring in self.rings:
                ring.clear()
            self.end = 0
            return False  # replay required after eviction
        return True


def conv(rows, coeffs, base, side):
    """Flattened [side,tap,group] projection. Left padding restarts at each block."""
    require(len(rows) == len(coeffs) == N and len(base) == 8 and side in (0, 1), "conv block")
    for row in chain(rows, base):
        check_vector(row, H)
    for row in coeffs:
        check_vector(row, 1536)
    result = []
    for t, dyn in enumerate(coeffs):
        acc = [0.0] * H
        for tap in range(min(t+1, 4)):
            k = 4*side + tap
            offset = k*(H//16)
            for i, (x, b) in enumerate(zip(rows[t-tap], base[k])):
                acc[i] += x * (b + dyn[offset + i//16])
        result.append(tuple(acc))
    return result


def attend_head(q, keys, head):
    """One of 24 query heads shares one of 8 K/V heads with two peers."""
    check_vector(q, D)
    require(0 <= head < 24 and keys, "empty attention")
    i = head//3 * D
    logits = [math.fsum(a*b for a, b in zip(q, pair.k[i:i+D])) / math.sqrt(D) for pair in keys]
    peak = max(logits)
    exp = [math.exp(score - peak) for score in logits]
    total = math.fsum(exp)
    return tuple(math.fsum(a * pair.v[j] for a, pair in zip(exp, keys)) / total
                 for j in range(i, i+D))


def attend(q, history, block, pos, layer):
    require(len(block) == N and 0 <= layer < 5, "incomplete noncausal block")
    check_vector(q, H)
    # Sliding window includes the query. All later rows in this block remain visible.
    keys = [pair for p, pair in history if layer == 4 or p > pos-4096] + list(block)
    return tuple(chain.from_iterable(attend_head(q[i:i+D], keys, i//D) for i in range(0, H, D)))


def swiglu(gate, up):
    require(len(gate) == len(up) == 12288, "MLP geometry")
    return tuple(x * y / (1 + math.exp(-x)) if x >= 0 else
                 x * y * math.exp(x) / (1 + math.exp(x)) for x, y in zip(gate, up))


def forward(w, embeddings, cache, owner, epoch, start, anchor):
    """Compute every hidden row. A requested shorter output is handled only by select()."""
    require(cache.ready(owner, epoch, start) and start + N <= LIMIT, "missing prefix")
    rows = [embeddings(token(anchor))] + [embeddings(MASK)] * (N-1)
    for layer in range(5):
        stem = f"layers.{layer}."
        for branch, norm in (("attention", "input_layernorm"), ("mlp", "post_attention_layernorm")):
            prefix = stem + branch + "_conv."
            x = [rms(row, w.get(stem+norm+".weight")) for row in rows]
            dyn = [w.mul(prefix+"kernel_projection.weight", row) for row in x]
            base = [w.get(prefix+"base_kernel", i) for i in range(8)]
            x = conv(x, dyn, base, 0)
            if branch == "attention":
                p = stem+"self_attn."
                kv = [project_kv(w, row, layer, start+i) for i, row in enumerate(x)]
                q = [norm_rope(w.mul(p+"q_proj.weight", row), w.get(p+"q_norm.weight"),
                               layer, start+i) for i, row in enumerate(x)]
                y = [w.mul(p+"o_proj.weight", attend(query, cache.rings[layer], kv,
                                                     start+i, layer)) for i, query in enumerate(q)]
            else:
                p = stem+"mlp."
                y = [w.mul(p+"down_proj.weight", swiglu(w.mul(p+"gate_proj.weight", row),
                                                         w.mul(p+"up_proj.weight", row))) for row in x]
            y = conv(y, dyn, base, 1)
            rows = [tuple(a+b for a, b in zip(row, delta)) for row, delta in zip(rows, y)]
    return [rms(row, w.get("norm.weight")) for row in rows]


def transition(w, gate, predecessors, candidates):
    """Pack candidate IDs followed by predecessor-major scores (32 + 32*32)."""
    check_vector(gate, RANK)
    require(len(predecessors) in (1, TOP) and len(candidates) == TOP, "selector geometry")
    ids = tuple(token(i) for i, _ in candidates)
    require(len(set(ids)) == TOP, "duplicate candidate")
    nxt = [w.get("candidate_selector.successor_codebook", i) for i in ids]
    scores = []
    for prev in predecessors:
        pred = w.get("candidate_selector.predecessor_codebook", token(prev))
        check_vector(pred, RANK)
        cond = tuple(a*b for a, b in zip(gate, pred))
        for succ, (_, unary) in zip(nxt, candidates):
            check_vector(succ, RANK)
            scores.append(unary + math.fsum(a*b for a, b in zip(cond, succ)))
    if len(predecessors) == 1:
        scores *= TOP
    check_vector(scores, TOP*TOP)
    return ids + tuple(scores)


def select(w, hidden, anchor, top_k, count):
    require(len(hidden) == N and type(count) is int and 0 <= count < N, "output rows")
    preds, index = (token(anchor),), 0
    packed, active = [(0,) * (TOP + TOP*TOP)], []
    for x in hidden[1:count+1]:
        gate = w.mul("candidate_selector.hidden_projection.weight", x)
        row = transition(w, gate, preds, top_k(x))
        scores = row[TOP + index*TOP:TOP + (index+1)*TOP]
        index = max(range(TOP), key=scores.__getitem__)
        preds = row[:TOP]
        active.append(preds[index])
        packed.append(row)
    return packed, active


def top32(logits):
    """Stable full target-head reference. Identity ID mapping is a test assumption."""
    import heapq
    check_vector(logits, VOCAB)
    return heapq.nlargest(TOP, enumerate(logits), key=lambda pair: (pair[1], -pair[0]))
