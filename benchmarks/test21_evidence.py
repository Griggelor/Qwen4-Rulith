"""One Test21 process. Only enums and bounded numeric evidence leave this parser."""
import re
from test20_evidence import FreshScoreEvidence

PROFILE=re.compile(r"Q4R_TEST21_PROFILE schema=1 selected=(reference|fresh-score|rank-cache-check|rank-cache|mtp-presence|combined) graphs_off=([01])")
CACHE=re.compile(r"Q4R_RANK_CACHE schema=1 role=target queries=3 layers=10 blocks=([0-9]{4,5}) full=([01]) dirty=([0-9]{1,5}) rebuilt=([0-9]{1,5}) checked=([01]) count=([1-9][0-9]{0,8})")
ADMIT=re.compile(r"Q4R_MTP_ADMISSION schema=1 initialized_mtp=([01]) depth2=([01]) snapshot=([01])")
MTP=re.compile(r"Q4R_MTP_PRESENCE schema=1 position=([12]) adjusted=1")

class Test21Evidence:
    def __init__(self):
        self.profile=None
        self.n=0
        self.issues=set()
        self.counters=[0,0]
        self.positions=set()
        self.snapshots=set()
        self.failure=False
        self.score=FreshScoreEvidence()

    def observe(self,line):
        if "Q4R_RANK_CACHE_MISMATCH" in line:
            self.failure=True
        self.score.observe(line)

    def consume(self,s):
        if self.profile and s.startswith("Q4R_FRESH_"):
            return self.score.consume(s)
        if not s.startswith(("Q4R_TEST21_PROFILE","Q4R_RANK_CACHE","Q4R_MTP_PRESENCE","Q4R_MTP_ADMISSION")):
            return False
        self.n+=1
        p=PROFILE.fullmatch(s)
        c=CACHE.fullmatch(s)
        m=MTP.fullmatch(s)
        a=ADMIT.fullmatch(s)
        if p:
            if self.profile or self.n!=1:
                self.issues.add("MIXED_PROFILES")
            self.profile=p[1]
            if int(p[2])!=int(p[1]=="rank-cache-check"):
                self.issues.add("GRAPH_MODE")
        elif c:
            n,full,dirty,rebuilt,checked,count=map(int,c.groups())
            if self.profile not in ("rank-cache","rank-cache-check","combined"):
                self.issues.add("UNEXPECTED_CACHE")
            if checked!=int(self.profile=="rank-cache-check"):
                self.issues.add("CHECK_MODE")
            if not (8192<=n<=65536 and (dirty==rebuilt==n if full else dirty<=8 and rebuilt==8)):
                self.issues.add("INVALID_LAYOUT")
            prev=self.counters[full]
            if count!=(prev+1 if prev<3 else (prev//64+1)*64):
                self.issues.add("INCOMPLETE_COUNTERS")
            if not full and not self.counters[1]:
                self.issues.add("NO_SEED")
            self.counters[full]=count
        elif a:
            if self.profile not in ("mtp-presence","combined"):
                self.issues.add("UNEXPECTED_ADMISSION")
            if a[3]=="1" and (a[1]!="1" or a[2]!="1"):
                self.issues.add("BAD_ADMISSION")
            if int(a[3]) in self.snapshots:
                self.issues.add("DUPLICATE_ADMISSION")
            self.snapshots.add(int(a[3]))
        elif m:
            if 1 not in self.snapshots:
                self.issues.add("MISSING_SNAPSHOT")
            if self.profile not in ("mtp-presence","combined"):
                self.issues.add("UNEXPECTED_PROPOSAL")
            if int(m[1]) in self.positions:
                self.issues.add("DUPLICATE_POSITION")
            self.positions.add(int(m[1]))
        else:
            self.issues.add("INVALID_RECORD")
        return True

    def summary(self,mixed=False):
        issues=self.issues.copy()
        p=self.profile
        active=bool(self.n or self.failure)
        if active and (not p or mixed):issues.add("MIXED_PROFILES")
        if self.failure or (active and self.score.failed):issues.add("COMPARISON_FAILED")
        diag=p=="rank-cache-check"
        if self.score.counts:
            self.score.selected="reference" if p=="reference" else ("fresh-score-check" if diag else "fresh-score")
            issues.update(self.score.summary()["issues"])
        inc,full=self.counters
        cache=p in ("rank-cache","rank-cache-check","combined")
        prop=p in ("mtp-presence","combined")
        score="target_3" in self.score.shapes["dispatch"]
        if not active:state="NO_OBSERVATIONS"
        elif issues:state="REVIEW_REQUIRED"
        elif cache and not inc:state="NO_INCREMENTAL_SAMPLE"
        elif prop and 1 not in self.snapshots:state="NO_ADMITTED_SNAPSHOT"
        elif prop and len(self.positions)!=2:state="PROPOSAL_INCOMPLETE"
        elif p in ("fresh-score","mtp-presence") and not score:state="NO_FRESH_TARGET"
        elif diag:state="INCREMENTAL_KEY_CHECK_OBSERVED"
        elif p=="reference":state="REFERENCE_SELECTED"
        else:state="EXPERIMENT_OBSERVED"
        return dict(state=state,profile=p,issues=sorted(issues),observations=self.n+int(self.failure),
                    last_incremental=inc,last_full=full,positions=sorted(self.positions),snapshots=sorted(self.snapshots),
                    fresh_samples=self.score.shapes,speedup="NOT_ESTABLISHED",quality="NOT_ESTABLISHED")
