"""One Studio process. Only parsed enums and bounded counts, never raw log text."""
import collections
import re

PROFILE = re.compile(r"Q4R_TEST20_PROFILE schema=1 selected=(reference|reference-graphs-off|fresh-score|fresh-score-check) graphs_off=([01])")
SHAPE = r" schema=1 role=(target|mtp) blocks=([0-9]{4,5}) queries=([1-4])"
GRAPH = re.compile("Q4R_FRESH_GRAPH" + SHAPE)
SCORE = re.compile("Q4R_FRESH_SCORE" + SHAPE + " checked=([01])")


class FreshScoreEvidence:
    def __init__(self):
        self.selected = None
        self.counts = collections.Counter()
        self.shapes = {"graph": {}, "dispatch": {}, "check": {}}
        self.issues = set()
        self.failed = False

    def observe(self, line):
        if "IDX_SCORE_DEC check failed" in line or ("IDX_SCORE_DEC check: element" in line and " differs:" in line):
            self.failed = True

    def consume(self, s):
        if s.startswith("Q4R_TEST20_PROFILE"):
            self.counts["profile"] += 1
            m = PROFILE.fullmatch(s)
            if not m or int(m[2]) != int(m[1] in ("reference-graphs-off", "fresh-score-check")):
                self.issues.add("INVALID_PROFILE")
            elif self.selected:
                self.issues.add("MULTIPLE_PROFILES")
            else:
                self.selected = m[1]
            return True
        if not s.startswith("Q4R_FRESH_"):
            return False
        m = GRAPH.fullmatch(s) or SCORE.fullmatch(s)
        if not m or not 8192 <= int(m[2]) <= 65536:
            self.counts["invalid"] += 1
            self.issues.add("INVALID_SHAPE")
            return True
        kind = "graph" if m.re is GRAPH else ("check" if m[4] == "1" else "dispatch")
        key = m[1] + "_" + m[3]
        if key in self.shapes[kind]:
            self.issues.add("REPEATED_SAMPLE")
        self.shapes[kind][key] = int(m[2])
        self.counts[kind] += 1
        return True

    def summary(self, other_profile=False):
        issues = self.issues.copy()
        state = "NO_OBSERVATIONS"
        if self.counts:
            if other_profile or not self.selected:
                issues.add("AMBIGUOUS_PROFILE")
            if self.failed:
                issues.add("SCORE_COMPARISON_FAILED")
            if self.selected in ("reference", "reference-graphs-off"):
                state = "REFERENCE_SELECTED"
                if any(self.shapes.values()):
                    issues.add("EXPERIMENT_IN_REFERENCE")
            else:
                checked = self.selected == "fresh-score-check"
                actual = self.shapes["check" if checked else "dispatch"]
                if self.shapes["dispatch" if checked else "check"]:
                    issues.add("WRONG_MODE")
                if set(actual) - set(self.shapes["graph"]):
                    issues.add("NO_GRAPH_FOR_SAMPLE")
                if checked and set(self.shapes["graph"]) - set(actual):
                    issues.add("PARTIAL_CHECK")
                # Graph reservation and execution can record different first sizes.
                # A width match does not establish a per-block or per-layer census.
                if "target_3" in actual:
                    state = "TARGET_WIDTH3_CHECK_OBSERVED" if checked else "TARGET_WIDTH3_DISPATCH_OBSERVED"
                else:
                    state = "TARGET_WIDTH3_NOT_ESTABLISHED"
        return dict(state="REVIEW_REQUIRED" if issues else state, profile=self.selected,
                    marker_counts=dict(self.counts), first_blocks=self.shapes, issues=sorted(issues),
                    model_quality="NOT_ESTABLISHED", speedup="NOT_ESTABLISHED")
