"""One Studio process. Keep GPU probe evidence separate from generation time."""
import re
from test22_evidence import Test22Evidence, PROFILE as PREVIOUS

PROFILE = "Q4R_TEST23_PROFILE schema=1 selected=pool-fused graphs_off=0"
LAYER = r" schema=1 layer=([0-9]{1,2}) blocks=([0-9]{4,5})"
EVENT_US = r"(-?[0-9]{1,9}\.[0-9]{2})"
CHECK = re.compile(r"Q4R_POOL23_CHECK"+LAYER+r" equal=([01]) ref_us="+EVENT_US+r" fused_us="+EVENT_US)
RUN = re.compile(r"Q4R_POOL23_RUN"+LAYER+r" fused=1")
REQUEST = re.compile(r"Q4R_REQUEST schema=1 ctx=[0-9]{1,10} cached=[0-9]{1,10} pp=[0-9]{1,10} "
    r"gen=([0-9]{1,10}) drafted=([0-9]{1,10}) accepted=([0-9]{1,10}) verifies=([0-9]{1,10}) "
    r"pp_ms=[0-9]{1,12}\.[0-9]{3} gen_ms=([0-9]{1,12}\.[0-9]{3}) "
    r"clone_kept=[0-9]{1,10} clone_skipped=[0-9]{1,10} restores=[0-9]{1,10}")


class Test23Evidence(Test22Evidence):
    def __init__(self):
        super().__init__()
        self.probes = {}
        self.runs = set()
        self.skip = False
        self.requests = self.tokens = self.rounds = 0
        self.drafts = self.accepted = self.usec = 0

    def consume(self, s):
        if s.startswith("Q4R_TEST23_PROFILE"):
            # Reuse the unchanged MTP2 and fresh-score admission rules.
            if s != PROFILE:
                self.issues.add("INVALID_PROFILE")
                self.n += 1
                return True
            return super().consume(PREVIOUS)
        if s.startswith("Q4R_POOL23_"):
            self.n += 1
            if not self.profile:
                self.issues.add("MISSING_PROFILE")
            check = CHECK.fullmatch(s)
            hit = check or RUN.fullmatch(s)
            if s == "Q4R_POOL23_SKIP schema=1 reason=layout":
                self.skip = True
            elif not hit or int(hit[1]) > 40 or not 8192 <= int(hit[2]) <= 65536:
                self.issues.add("INVALID_POOL_RECORD")
            else:
                layer = int(hit[1])
                if check:
                    if layer in self.probes:
                        self.issues.add("REPEATED_PROBE")
                    if check[3] != "1":
                        self.issues.add("F16_MISMATCH")
                    # The equality flag comes from a buffer comparison. Discard
                    # the event pair together if either interval is unusable.
                    ref, fused = float(check[4]), float(check[5])
                    if min(ref, fused) <= 0:
                        self.issues.add("INVALID_POOL_TIMING")
                        ref = fused = None
                    self.probes[layer] = dict(blocks=int(check[2]), equal=check[3]=="1",
                                              ref_us=ref, fused_us=fused)
                elif not self.probes.get(layer, {}).get("equal"):
                    self.issues.add("UNVERIFIED_DISPATCH")
                else:
                    self.runs.add(layer)
            return True
        if not self.profile or s.startswith("Q4R_TEST22_PROFILE"):
            return False
        if s.startswith("Q4R_REQUEST"):
            m = REQUEST.fullmatch(s)
            if not m:
                self.issues.add("INVALID_REQUEST")
                return False
            gen, drafted, accepted, rounds = map(int, m.groups()[:4])
            micro = int(m[5].replace(".", ""))
            if not rounds or not micro or not gen or accepted > drafted or drafted != 2*rounds:
                self.issues.add("NON_MTP2_REQUEST")
            else:
                self.requests += 1
                self.tokens += gen
                self.rounds += rounds
                self.drafts += drafted
                self.accepted += accepted
                self.usec += micro
            return False
        return super().consume(s)

    def summary(self, mixed=False):
        result = super().summary(mixed)
        result.update(profile="pool-fused" if self.profile else None,
                      probes=self.probes.copy(), active_layers=sorted(self.runs), layout_skip=self.skip,
                      requests=self.requests, tokens=self.tokens, rounds=self.rounds,
                      ms_per_round=self.usec/(1000*self.rounds) if self.rounds else None,
                      tokens_per_s=self.tokens*1e6/self.usec if self.usec else None,
                      acceptance=self.accepted/self.drafts if self.drafts else None)
        if result["state"] == "EXPERIMENT_OBSERVED":
            if not any(layer<40 for layer in self.runs):
                result["state"] = "NO_TARGET_POOL_DISPATCH"
            elif not self.rounds:
                result["state"] = "NO_COMPLETED_MTP2_REQUEST"
            else:
                result["state"] = "TARGET_POOL_OBSERVED"
        return result
