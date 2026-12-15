"""One Test24 process. Count only bounded diagnostics and completed requests."""
import re
from test23_evidence import Test23Evidence, PROFILE as PREVIOUS, LAYER

PROFILE = "Q4R_TEST24_PROFILE schema=1 selected=verify-rms graphs_off=0"
FIELDS = ("mean", "norm", "rope", "legacy_norm", "half_diff")
CHECK = re.compile(r"Q4R_POOL24_CHECK" + LAYER + "".join(" "+f+r"=([0-9]{1,7})" for f in FIELDS)
                   + r" first=(-1|[0-9]{1,7}) equal=([01])")
RUN = re.compile(r"Q4R_POOL24_RUN" + LAYER + r" fused=1")


class Test24Evidence(Test23Evidence):
    def __init__(self):
        super().__init__()
        self.allocation_skip = False

    def consume(self, s):
        if s.startswith("Q4R_TEST24_PROFILE"):
            if s != PROFILE:
                self.issues.add("INVALID_PROFILE")
                self.n += 1
                return True
            return super().consume(PREVIOUS)
        if s.startswith("Q4R_POOL24_"):
            self.n += 1
            if not self.profile:
                self.issues.add("MISSING_PROFILE")
            check = CHECK.fullmatch(s)
            hit = check or RUN.fullmatch(s)
            if s == "Q4R_POOL24_SKIP schema=1 reason=layout":
                self.skip = True
            elif s == "Q4R_POOL24_SKIP schema=1 reason=allocation":
                self.allocation_skip = True
            elif not hit or int(hit[1]) > 40 or not 8192 <= int(hit[2]) <= 65536:
                self.issues.add("INVALID_POOL_RECORD")
            else:
                layer, blocks = int(hit[1]), int(hit[2])
                if check:
                    counts = dict(zip(FIELDS, map(int, check.groups()[2:7])))
                    first, equal = int(check[8]), check[9]=="1"
                    size = blocks*128
                    if (max(counts.values()) > size or equal != (counts["half_diff"]==0)
                            or (equal and first!=-1) or (not equal and not 0<=first<size)):
                        self.issues.add("INVALID_POOL_RECORD")
                        return True
                    if layer in self.probes:
                        self.issues.add("REPEATED_PROBE")
                    if not equal:
                        self.issues.add("F16_MISMATCH")
                    if counts["mean"] or counts["norm"] or counts["rope"]:
                        self.issues.add("F32_MISMATCH")
                    self.probes[layer] = dict(blocks=blocks, equal=equal, first=first, **counts)
                elif not self.probes.get(layer, {}).get("equal"):
                    self.issues.add("UNVERIFIED_DISPATCH")
                else:
                    self.runs.add(layer)
            return True
        if not self.profile or s.startswith(("Q4R_TEST23_PROFILE", "Q4R_POOL23_")):
            return False
        return super().consume(s)

    def summary(self, mixed=False):
        result = super().summary(mixed)
        result.update(profile="verify-rms" if self.profile else None,
                      allocation_skip=self.allocation_skip,
                      legacy_norm_differences=sum(p["legacy_norm"] for p in self.probes.values()))
        return result
