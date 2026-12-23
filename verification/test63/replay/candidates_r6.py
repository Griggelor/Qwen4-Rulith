"""Bounded, deterministic CPU shadow for segmented lookup and candidate counts.

This is not an engine path or a sampler. Token IDs are synthetic nonnegative u32.
"""
from dataclasses import dataclass
from fractions import Fraction
from reference import Proposal

WINDOW = 16384
MIN_SUFFIX = 8
LONG_SUFFIX = 16
MAX_SUFFIX = 32
CACHE_SLOTS = 4096
CANDIDATES = 4
MAX_COUNT = 2**32 - 1
MAX_DRAFT = 3


def token(x):
    if type(x) is not int or not 0 <= x < 2**32:
        raise ValueError('invalid token')
    return x


def tokens(xs):
    return tuple(token(x) for x in xs)


def bucket(key):
    # Stable FNV-1a-style slot choice; the entire suffix is still checked.
    h = 2166136261
    for x in key:
        h = ((h ^ x) * 16777619) & 0xffffffff
    return h % CACHE_SLOTS


@dataclass(frozen=True)
class Prepared:
    epoch: int
    version: int
    base: tuple
    branch: tuple
    continuation: tuple


class Shadow:
    """One instance per slot. The caller must mark every semantic boundary."""
    def __init__(self):
        self.epoch = 0
        self.version = 0
        self.history = ()
        self.cache = {}  # slot -> (full suffix, {ID: [confirmed, rejected]})
        self.prepared = []

    def boundary(self):
        """Call for role, media, tool, thought, rewind, reset, or slot reuse."""
        self.epoch += 1
        self.version += 1
        self.history = ()
        self.cache.clear()
        self.prepared.clear()

    def confirm(self, values):
        seq = tokens(values)
        self.history = (self.history + seq)[-WINDOW:]
        self.version += len(seq)

    def _key(self, suffix):
        key = tokens(suffix)
        if not MIN_SUFFIX <= len(key) <= MAX_SUFFIX or self.history[-len(key):] != key:
            raise ValueError('suffix is not the current confirmed segment')
        return key

    def observe(self, suffix, offered, confirmed):
        """Count distinct offered IDs once per event, independently by outcome.

        Caller labels individual confirmed/rejected observations separately. A
        collision replaces the old entry and never transfers its counters.
        """
        key = self._key(suffix)
        if type(confirmed) is not bool: raise ValueError('invalid outcome')
        ids = sorted(set(tokens(offered)))
        if len(ids) > CANDIDATES: raise ValueError('too many candidates in event')
        idx = bucket(key)
        old = self.cache.get(idx)
        data = {} if old is None or old[0] != key else {k: v[:] for k, v in old[1].items()}
        # Fixed capacity, deterministic eviction (smallest total, then highest ID).
        for item in ids:
            if item not in data:
                if len(data) == CANDIDATES:
                    victim = min(data, key=lambda x: (sum(data[x]), -x))
                    del data[victim]
                data[item] = [0, 0]
            j = 0 if confirmed else 1
            data[item][j] = min(MAX_COUNT, data[item][j] + 1)
        self.cache[idx] = (key, data)
        self.version += 1

    def candidates(self, suffix, include_rejected=False):
        key = self._key(suffix)
        if type(include_rejected) is not bool: raise ValueError('invalid mode')
        entry = self.cache.get(bucket(key))
        if entry is None or entry[0] != key: return ()
        data = entry[1]
        score = lambda i: data[i][0] + (data[i][1] if include_rejected else 0)
        return tuple((i, data[i][0], data[i][1]) for i in sorted(data, key=lambda i: (-score(i), i)) if score(i))

    @staticmethod
    def _lookup(history, query, limit, branch_len=0):
        if not 1 <= limit <= MAX_DRAFT: raise ValueError('invalid limit')
        # Do not let a match or continuation overlap the query occurrence.
        for size in range(min(MAX_SUFFIX, len(query)), MIN_SUFFIX - 1, -1):
            suffix = query[-size:]
            past_end = max(0, len(history) - max(0, size - branch_len))
            for start in range(past_end - size - 1, -1, -1):
                end = start + size
                if history[start:end] == suffix:
                    continuation = history[end:min(end + limit, past_end)]
                    if continuation:
                        return tuple(continuation), size
        return (), 0

    def lookup(self, limit=MAX_DRAFT):
        return self._lookup(self.history, self.history, limit)

    def prepare(self, branches):
        """M0: up to two hypothetical continuations; never mutates the slot."""
        branches = tuple(tokens(x) for x in branches)
        if len(branches) > 2 or any(not 1 <= len(x) <= 2 for x in branches):
            raise ValueError('invalid branches')
        result = []
        for branch in branches:
            hypothetical = (self.history + branch)[-WINDOW:]
            # Search only prior confirmed text, with no overlapping candidate.
            found, _ = self._lookup(self.history, hypothetical, MAX_DRAFT, len(branch))
            result.append(Prepared(self.epoch, self.version, self.history, branch, found))
        self.prepared = result
        return tuple(result)

    def consume(self, prepared):
        if not isinstance(prepared, Prepared): raise ValueError('invalid preparation')
        if not any(item is prepared for item in self.prepared): return ()
        self.prepared = [item for item in self.prepared if item is not prepared]
        expected = (prepared.base + prepared.branch)[-WINDOW:]
        if (self.epoch != prepared.epoch or self.version != prepared.version + len(prepared.branch)
                or self.history != expected):
            return ()
        return prepared.continuation


def mixed(mtp, continuation):
    """R2 shadow only: preserve MTP q; deterministic text gets delta q."""
    mtp = tuple(mtp)
    if len(mtp) not in (1, 2): raise ValueError('need one or two MTP proposals')
    for p in mtp:
        if not isinstance(p, Proposal) or p.source != 'mtp': raise ValueError('invalid MTP')
        p.validate()
    text = tokens(continuation)[:MAX_DRAFT-len(mtp)]
    return mtp + tuple(Proposal(x, 'text', ((x, Fraction(1)),)) for x in text)


def pattern_counts(sequence, *, safe_text=False, numeric_values=None, tokenizer_validated=False):
    """R3 count-only; caller asserts safe confirmed text and validated numbers."""
    seq = tokens(sequence)
    if safe_text is not True: return {'repeat': 0, 'cycle': 0, 'numeric': 0}
    repeat = sum(a == b for a,b in zip(seq,seq[1:]))
    cycle = sum(seq[i:i+2] == seq[i+2:i+4] and seq[i] != seq[i+1] for i in range(len(seq)-3))
    numeric = 0
    if tokenizer_validated is True and numeric_values is not None:
        nums = tuple(numeric_values)
        if any(type(x) is not int for x in nums): raise ValueError('invalid numbers')
        numeric = sum(nums[i+1]-nums[i] == nums[i+2]-nums[i+1] != 0 for i in range(len(nums)-2))
    return {'repeat': repeat, 'cycle': cycle, 'numeric': numeric}
