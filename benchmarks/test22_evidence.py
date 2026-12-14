"""One Test22 Studio process. Capture eligibility and actual adjustment separately."""
import re
from test21_evidence import ADMIT, Test21Evidence

PROFILE = "Q4R_TEST22_PROFILE schema=1 selected=mtp-presence graphs_off=0"
LIMIT = re.compile(r"Q4R_MTP_LIMIT schema=1 configured=([0-9]{1,10}) capacity=([0-9]{1,10}) slots=([0-9]{1,6})")


class Test22Evidence(Test21Evidence):
    def __init__(self):
        super().__init__()
        self.pending = None
        self.limits = {}

    def observe(self, line):
        self.score.observe(line)
        if self.profile and "ROCm error:" in line:
            self.issues.add("GPU_ERROR")

    def consume(self, s):
        if s.startswith("Q4R_TEST22_PROFILE"):
            self.n += 1
            if self.n != 1 or s != PROFILE:
                self.issues.add("INVALID_PROFILE")
            else:
                self.profile = "mtp-presence"
            return True
        if s.startswith("Q4R_MTP_LIMIT"):
            self.n += 1
            match = LIMIT.fullmatch(s)
            if self.pending is None or not match:
                self.issues.add("UNPAIRED_LIMIT")
                return True
            depth, ready = self.pending
            self.pending = None
            configured, capacity, slots = map(int, match.groups())
            if (max(configured, capacity) > 2147483647 or not capacity or not slots or
                    depth != (configured == 2 and capacity >= 2) or (ready and slots != 1)):
                self.issues.add("INCONSISTENT_LIMIT")
            else:
                self.limits[str(ready)] = dict(configured=configured, capacity=capacity, slots=slots)
            return True
        if not self.profile or s.startswith("Q4R_TEST21_PROFILE"):
            return False
        a = ADMIT.fullmatch(s)
        if a:
            if self.pending is not None:
                self.issues.add("MISSING_LIMIT")
            self.pending = int(a[2]), int(a[3])
        if s.startswith("Q4R_MTP_PRESENCE") and "1" not in self.limits:
            self.issues.add("MISSING_READY_LIMIT")
        return super().consume(s)

    def summary(self, mixed=False):
        result = super().summary(mixed)
        if self.pending is not None:
            result["issues"] = sorted(set(result["issues"]) | {"MISSING_LIMIT"})
            result["state"] = "REVIEW_REQUIRED"
        result["limits_by_snapshot"] = self.limits.copy()
        return result
