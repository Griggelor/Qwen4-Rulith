"""P3 offline planner: redistribute only the last two pieces of each safe segment."""
from dataclasses import dataclass
import math
from typing import Mapping, Sequence


@dataclass(frozen=True)
class Segment:
    start: int
    end: int
    pieces: tuple[int, ...]
    # Set false when checkpoint refusal, late truncation, or another constraint
    # makes the last pair unsafe to rearrange.
    mutable: bool = True


def plan(segments: Sequence[Segment], cost: Mapping[int, float], limit: int = 2048) -> list[Segment]:
    """Use measured per-width costs only. Unknown widths cannot be candidates.

    Every segment end is a hard boundary; gaps may represent media. Cost
    values must already be calibrated for the relevant segment and conditions.
    With uncertain calibration or an unknown baseline cost, keep the baseline.
    """
    if type(limit) is not int or limit <= 0:
        raise ValueError('limit must be a positive integer')
    for width, value in cost.items():
        if type(width) is not int or not 1 <= width <= limit:
            raise ValueError('invalid measured width')
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError('invalid measured cost')
    result = []
    last_end = None
    for s in segments:
        if (type(s.start) is not int or type(s.end) is not int or s.start < 0 or s.end <= s.start or
                (last_end is not None and s.start < last_end) or type(s.mutable) is not bool):
            raise ValueError('invalid or overlapping segment')
        if (not s.pieces or any(type(n) is not int or not 1 <= n <= limit for n in s.pieces)
                or sum(s.pieces) != s.end-s.start):
            raise ValueError('baseline must cover segment within limit')
        last_end = s.end
        if not s.mutable or len(s.pieces) < 2:
            result.append(s)
            continue
        left, right = s.pieces[-2:]
        if left not in cost or right not in cost:
            result.append(s)
            continue
        best = (left, right)
        best_cost = cost[left] + cost[right]
        total = left + right
        for first in range(max(1, total-limit), min(limit, total-1)+1):
            second = total-first
            if first not in cost or second not in cost:
                continue
            candidate_cost = cost[first]+cost[second]
            if candidate_cost < best_cost:
                best, best_cost = (first,second), candidate_cost
        result.append(Segment(s.start,s.end,s.pieces[:-2]+best,s.mutable))
    return result
