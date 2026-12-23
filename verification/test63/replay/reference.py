"""CPU-only, deterministic models; no engine imports or production state."""
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite


@dataclass(frozen=True)
class State:
    kv: tuple = ()
    index: tuple = ()
    gdp: int = 7
    conv: tuple = ()

    def step(self, token):
        # Distinct position, visibility, recurrence and history witnesses. This is
        # deliberately non-commutative and is not the GPU model implementation.
        pos = len(self.kv)
        return State(self.kv + (token,), self.index + ((pos, token),),
                     (self.gdp * 17 + token + pos) % 1000003,
                     (self.conv + (token,))[-3:])


def serial(state, tokens):
    for token in tokens:
        state = state.step(token)
    return state


@dataclass(frozen=True)
class Proposal:
    token: int
    source: str
    q: tuple  # immutable (id, Fraction) pairs for this position

    def validate(self):
        if self.source not in ('mtp', 'text') or not self.q:
            raise ValueError('unknown source or missing q')
        ids = [x for x, _ in self.q]
        if len(set(ids)) != len(ids):
            raise ValueError('duplicate ids in a distribution')
        if any(not isinstance(p, Fraction) or p < 0 for _, p in self.q):
            raise ValueError('bad probability')
        q = dict(self.q)
        if sum(q.values()) != 1 or q.get(self.token, 0) <= 0:
            raise ValueError('proposal not drawn from normalized q')
        if self.source == 'text' and q != {self.token: Fraction(1)}:
            raise ValueError('text must have delta q')


def verify_chain(base, proposals, target_draws, abort_at=None, eos=None):
    """Target-draw-and-compare reference. Pending correction/bonus not in KV.

    abort_at is a draw index, before that draw; abort rolls back the full round.
    Caller supplies full serial target draws, not probabilities or RNG state.
    """
    if len(proposals) > 3 or len(target_draws) < len(proposals) + 1:
        raise ValueError('at most three proposals and one bonus draw required')
    seen_text = False
    for p in proposals:
        p.validate()
        if seen_text and p.source == 'mtp':
            raise ValueError('MTP after text has no established state contract')
        seen_text |= p.source == 'text'
    # Speculatively computed branch snapshots include all proposed tokens.
    snapshots = [base]
    for p in proposals:
        snapshots.append(snapshots[-1].step(p.token))
    emitted = []
    for i, p in enumerate(proposals):
        if abort_at == i:
            return base, (), None, 'abort'
        draw = target_draws[i]
        emitted.append(draw)
        if draw != p.token:
            return snapshots[i], tuple(emitted), draw, 'mismatch'
        if eos is not None and draw == eos:
            # Terminal token is emitted; no following model state is needed.
            return snapshots[i], tuple(emitted), draw, 'eos'
    if abort_at == len(proposals):
        return base, (), None, 'abort'
    bonus = target_draws[len(proposals)]
    emitted.append(bonus)
    return snapshots[-1], tuple(emitted), bonus, 'bonus'


def build_tree(base, parents, tokens):
    if len(parents) != 4 or len(tokens) != 4 or parents[0] != -1:
        raise ValueError('need one root and three nodes')
    states = [base]  # root is the already-computed anchor
    paths = [()]
    for i in range(1, len(parents)):
        parent = parents[i]
        if not 0 <= parent < i:
            raise ValueError('parent must precede child')
        if any(parents[j] == parent and tokens[j] == tokens[i] for j in range(1, i)):
            raise ValueError('duplicate child token')
        paths.append(paths[parent] + (tokens[i],))
        states.append(states[parent].step(tokens[i]))
    return paths, states


def walk_tree(base, parents, tokens, draws, abort_at=None):
    paths, states = build_tree(base, parents, tokens)
    node, emitted = 0, []
    for depth, token in enumerate(draws):
        if depth == abort_at:
            return (), base, None
        emitted.append(token)
        matches = [i for i in range(1, 4) if parents[i] == node and tokens[i] == token]
        if not matches:
            return tuple(emitted), states[node], token  # open correction/bonus
        node = matches[0]
    # Reached the caller's output budget on a matched node: no bonus draw.
    return tuple(emitted), states[node], None


@dataclass(frozen=True)
class Evidence:
    rounds: int
    emitted: int
    wall_ms: float  # inclusive round cost, excludes one-time switch cost
    switch_ms: float = 0.0

    def rate(self, horizon, minimum_rounds):
        if (type(self.rounds) is not int or type(self.emitted) is not int or
            self.rounds < minimum_rounds or self.emitted <= 0 or
            not isfinite(horizon) or horizon <= 0 or
            not isfinite(self.wall_ms) or not isfinite(self.switch_ms) or
            self.wall_ms <= 0 or self.switch_ms < 0):
            return None
        mean_y = self.emitted / self.rounds
        mean_c = self.wall_ms / self.rounds + self.switch_ms / horizon
        return 1000 * mean_y / mean_c


def choose(evidence, eligible, baseline, horizon, override=None, minimum_rounds=3):
    """No exploration: choose before a draw, or return an untouched override."""
    if override is not None:
        return override
    if minimum_rounds < 1 or not isfinite(horizon) or horizon <= 0 or baseline not in eligible or 'AR' not in eligible:
        raise ValueError('invalid calibration settings')
    ranked = []
    for name in sorted(eligible):
        item = evidence.get(name)
        rate = item.rate(horizon, minimum_rounds) if item else None
        if rate is not None:
            ranked.append((rate, name))
    # Without a calibrated short reference, do not activate any adaptive option.
    if baseline not in {name for _, name in ranked}:
        return baseline
    # Stable tie: baseline first, then lexicographic.
    return max(ranked, key=lambda x: (x[0], x[1] == baseline, tuple(-ord(c) for c in x[1])))[1]
