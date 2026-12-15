"""One flash-pool process. Only return bounded keys and numeric aggregates."""
import re
from test22_evidence import Test22Evidence, PROFILE as PREVIOUS
from test23_evidence import REQUEST

PROFILE = "Q4R_TEST25_PROFILE schema=1 selected=flash-pool graphs_off=0"
FIELDS = r" schema=1 family=([123]) layer=([0-9]{1,2}) queries=([1-4]) blocks=([0-9]{4,5})"
CHECK = re.compile("Q4R_POOL25_CHECK"+FIELDS+r" half_diff=([0-9]{1,7}) first=(-1|[0-9]{1,7}) equal=([01])")
RUN = re.compile("Q4R_POOL25_RUN"+FIELDS+r" fused=1")
SKIP = re.compile(r"Q4R_POOL25_SKIP schema=1 reason=(layout|allocation)")
FAMILY = {1:"qwen4_fresh", 2:"flash_exl3", 3:"flash_q4"}


class Test25Evidence(Test22Evidence):
    def __init__(self):
        super().__init__()
        self.probes = {}
        self.runs = set()
        self.skips = set()
        self.requests = self.tokens = self.rounds = 0
        self.drafts = self.accepted = self.usec = self.mtp2 = 0

    def pool(self, s):
        self.n += 1
        if not self.profile:
            self.issues.add("MISSING_PROFILE")
        skip = SKIP.fullmatch(s)
        if skip:
            self.skips.add(skip[1])
            return
        check = CHECK.fullmatch(s)
        hit = check or RUN.fullmatch(s)
        if not hit:
            self.issues.add("INVALID_POOL_RECORD")
            return
        family, layer, queries, blocks = map(int,hit.groups()[:4])
        if layer > (40 if family==1 else 47) or not 8192 <= blocks <= 65536:
            self.issues.add("INVALID_POOL_RECORD")
            return
        key = family, layer, queries
        if check:
            diff, first, equal = map(int,hit.groups()[4:])
            size = blocks*128
            if (diff > size or equal != (diff==0) or (equal and first!=-1)
                    or (not equal and not 0<=first<=size-diff)):
                self.issues.add("INVALID_POOL_RECORD")
            elif key in self.probes:
                self.issues.add("REPEATED_PROBE")
            else:
                if not equal:
                    self.issues.add("F16_MISMATCH")
                self.probes[key] = dict(family=FAMILY[family], layer=layer, queries=queries,
                                        blocks=blocks, half_diff=diff, first=first, equal=bool(equal))
        elif not self.probes.get(key,{}).get("equal"):
            self.issues.add("UNVERIFIED_DISPATCH")
        elif key in self.runs:
            self.issues.add("REPEATED_DISPATCH")
        else:
            self.runs.add(key)

    def consume(self, s):
        if s.startswith("Q4R_TEST25_PROFILE"):
            if s != PROFILE:
                self.issues.add("INVALID_PROFILE")
                self.n += 1
                return True
            return super().consume(PREVIOUS)
        if s.startswith("Q4R_POOL25_"):
            self.pool(s)
            return True
        if not self.profile or s.startswith(("Q4R_TEST22_PROFILE","Q4R_TEST21_PROFILE")):
            return False
        if s.startswith("Q4R_REQUEST"):
            m = REQUEST.fullmatch(s)
            if not m:
                self.issues.add("INVALID_REQUEST")
                return False
            gen, drafted, accepted, rounds = map(int,m.groups()[:4])
            micro = int(m[5].replace(".",""))
            if not micro or not gen or accepted > drafted or accepted > gen or (drafted and not rounds):
                self.issues.add("INVALID_REQUEST")
                return False
            self.requests += 1
            self.tokens += gen
            self.rounds += rounds
            self.drafts += drafted
            self.accepted += accepted
            self.usec += micro
            self.mtp2 += int(rounds>0 and drafted==2*rounds)
            return False
        return super().consume(s)

    def summary(self, mixed=False):
        result = super().summary(mixed)
        families = {key[0] for key in self.probes}
        if len(families)>1:
            result["issues"] = sorted(set(result["issues"])|{"MIXED_FAMILIES"})
        target = any(family!=1 or layer<40 for family,layer,_ in self.runs)
        if result["issues"]:
            result["state"] = "REVIEW_REQUIRED"
        elif self.profile:
            result["state"] = ("NO_TARGET_POOL_DISPATCH" if not target else
                               "NO_COMPLETED_REQUEST" if not self.requests else "TARGET_POOL_OBSERVED")
        result.update(profile="flash-pool" if self.profile else None,
                      probes=[dict(v,dispatched=k in self.runs) for k,v in sorted(self.probes.items())],
                      active_tuples=len(self.runs), skips=sorted(self.skips),
                      requests=self.requests, tokens=self.tokens, rounds=self.rounds,
                      ms_per_round=self.usec/(1000*self.rounds) if self.mtp2==self.requests>0 else None,
                      tokens_per_s=self.tokens*1e6/self.usec if self.usec else None,
                      acceptance=self.accepted/self.drafts if self.drafts else None)
        return result
