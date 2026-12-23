#!/usr/bin/env python3
"""Shadow-only ideal-arithmetic Q8_0 candidate screening; no inference or RNG."""
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
import math
import struct

BLOCK = 32
BLOCK_BYTES = 34  # ggml block_q8_0: little-endian binary16 scale, 32 signed bytes

class Fallback(Exception):
    """The caller must continue on the complete, unchanged reference path."""

@dataclass(frozen=True)
class Contract:
    order: tuple = ('temperature', 'top_p', 'min_p')
    temperature: float = 1.0
    top_p: float = 1.0
    min_p: Fraction = Fraction(1, 200)
    top_k: int = 0
    penalty: float = 0.0
    grammar: bool = False
    raw_logits: bool = False
    min_keep: int = 1
    rng_known: bool = True

@dataclass(frozen=True)
class Candidate:
    token_id: int
    score: Fraction

@dataclass(frozen=True)
class Result:
    candidates: tuple  # exact scores for all retained rows, ordered by score then ID
    support: tuple     # IDs surviving the toy min-p filter, ordered likewise
    screened: int
    estimated_first_pass_bytes: int
    estimated_rescore_bytes: int
    full_weight_bytes: int


def admit(c):
    if c != Contract():
        raise Fallback('unsupported sampler contract, ordering, RNG, or output')


def _f(v):
    if not isinstance(v, (int, float)) or not math.isfinite(v):
        raise Fallback('nonfinite or unsupported numeric input')
    return Fraction(v)


def read_rows(data, columns):
    if not isinstance(data, bytes) or columns <= 0 or columns % BLOCK:
        raise Fallback('invalid Q8_0 input or shape')
    row_bytes = columns // BLOCK * BLOCK_BYTES
    if not data or len(data) % row_bytes:
        raise Fallback('truncated Q8_0 rows')
    rows = []
    for i in range(0, len(data), row_bytes):
        blocks = []
        for p in range(i, i + row_bytes, BLOCK_BYTES):
            scale, *quants = struct.unpack_from('<e32b', data, p)
            if not math.isfinite(scale):
                raise Fallback('nonfinite block scale')
            # Negative Q8_0 scales are valid; interval uses their absolute value.
            blocks.append((_f(scale), tuple(quants)))
        rows.append(tuple(blocks))
    return tuple(rows)


def _log_bounds():
    # ln(1/200) = -(7 ln 2 + ln(25/16)). Atanh series with
    # a geometric upper bound for the positive omitted tail, all rational.
    def ln_ratio(t):
        s = Fraction(0)
        power = t
        for k in range(80):
            s += 2 * power / (2*k + 1)
            power *= t*t
        tail = 2 * power / (161 * (1 - t*t))
        return s, s + tail
    a, b = ln_ratio(Fraction(1, 3))
    c, d = ln_ratio(Fraction(9, 41))
    return -(7*b + d), -(7*a + c)

LOG_LO, LOG_HI = _log_bounds()


def _approx(q, bits):
    if bits == 1:
        return 64 if q >= 0 else -64
    if bits == 2:
        return min((-96, -32, 32, 96), key=lambda x: (abs(q-x), x))
    step = 4 if bits == 6 else 2
    # Floor split: the unsigned remainder is exactly 2 or 1 bits.
    return (q // step) * step


def _bound_row(row, x, bits):
    approx, error = Fraction(0), Fraction(0)
    for b, (scale, qs) in enumerate(row):
        xs = x[b*BLOCK:(b+1)*BLOCK]
        high = tuple(_approx(q, bits) for q in qs)
        # One byte per block stores a precomputed maximum integer residual.
        residual_max = max(abs(a - q) for a, q in zip(high, qs))
        approx += scale * sum((a*v for a, v in zip(high, xs)), Fraction(0))
        error += abs(scale) * residual_max * sum((abs(v) for v in xs), Fraction(0))
    return approx-error, approx+error


def full_product(row, x):
    # Separate direct Q8_0 dot product; does not use proxy or interval code.
    return sum((scale*q*x[b*BLOCK+j] for b, (scale, qs) in enumerate(row)
                for j, q in enumerate(qs)), Fraction(0))


def _ordered(values):
    ordered = sorted(values, key=lambda a: (-a.score, a.token_id))
    if any(a.score == b.score for a, b in zip(ordered, ordered[1:])):
        raise Fallback('tie order not qualified')
    return ordered


def _support(ordered):
    top = ordered[0].score
    out = []
    for item in ordered:
        diff = item.score - top
        if LOG_LO <= diff <= LOG_HI:
            raise Fallback('undecidable min-p boundary')
        if diff > LOG_HI:
            out.append(item.token_id)
    return tuple(out)


def screen(data, columns, query, bits, contract=Contract(), max_candidates=None):
    admit(contract)
    if bits not in (1, 2, 6, 7):
        raise Fallback('unsupported representation')
    rows = read_rows(data, columns)
    if len(query) != columns:
        raise Fallback('query shape mismatch')
    x = tuple(_f(v) for v in query)
    bounds = [_bound_row(r, x, bits) for r in rows]
    lower_max = max(a for a, _ in bounds)
    chosen = [i for i, (_, upper) in enumerate(bounds) if upper >= lower_max + LOG_LO]
    if not chosen or (max_candidates is not None and (max_candidates < 1 or len(chosen) > max_candidates)):
        raise Fallback('candidate capacity exceeded')
    candidates = _ordered([Candidate(i, full_product(rows[i], x)) for i in chosen])
    support = _support(candidates)
    blocks = len(rows) * (columns // BLOCK)
    # Ideal hypothetical packed representation, including binary16 scale and
    # residual bound byte. Excludes query, IDs, intermediates, build, and sync.
    packed_bytes = blocks * (2 + 1 + 4*bits)
    return Result(tuple(candidates), support, len(chosen), packed_bytes,
                  len(chosen) * (columns // BLOCK) * BLOCK_BYTES, len(data))


def reference(data, columns, query, contract=Contract()):
    admit(contract)
    rows = read_rows(data, columns)
    if len(query) != columns:
        raise Fallback('query shape mismatch')
    x = tuple(_f(v) for v in query)
    values = _ordered([Candidate(i, full_product(row, x)) for i, row in enumerate(rows)])
    return tuple(values), _support(values)
