"""Bounded Test26 evidence. Probe throughput never implies a fixed-depth benchmark."""
import re
from test25_evidence import Test25Evidence, PROFILE as PREVIOUS
from test23_evidence import REQUEST

PROFILE="Q4R_TEST26_PROFILE schema=1 selected=auto-mtp graphs_off=0"
AUTO=re.compile(r"Q4R_AUTO26 schema=1 eligible=([01]) flash=([01]) max=([0-9]{1,6}) clone_guard=([01])")
SAMPLE=re.compile(r"Q4R_AUTO26_SAMPLE schema=1 depth=([123]) samples=([0-9]{1,2}) tokens_s=([0-9]{1,7}\.[0-9]{3}) ms=([0-9]{1,5}\.[0-9]{3})")
SHAPE=r" schema=1 family=([23]) layer=([0-9]{1,2}) queries=([1-4])"
SCORE=re.compile("Q4R_SCORE26_CHECK"+SHAPE+r" blocks=([0-9]{4,5}) equal=([01])")
SCORE_RUN=re.compile("Q4R_SCORE26_RUN"+SHAPE+r" fused=1")
MASK=re.compile(r"Q4R_MASK26_CHECK schema=1 queries=([1-4]) rows=([01]) mask=([01])")
MASK_RUN=re.compile(r"Q4R_MASK26_RUN schema=1 queries=([1-4]) fused=1")


class Test26Evidence(Test25Evidence):
    def __init__(self):
        super().__init__()
        self.auto=None
        self.latest={}
        self.checks={}
        self.used=set()
        self.with_rounds=0

    def consume(self,s):
        if s.startswith("Q4R_TEST26_PROFILE"):
            if s==PROFILE:
                return super().consume(PREVIOUS)
            self.n+=1
            self.issues.add("INVALID_PROFILE")
            return True
        if s.startswith(("Q4R_AUTO26","Q4R_SCORE26","Q4R_MASK26")):
            self.n+=1
            if not self.profile:
                self.issues.add("MISSING_PROFILE")
            self.record(s)
            return True
        if not self.profile or s.startswith("Q4R_TEST25_PROFILE"):
            return False
        if s.startswith("Q4R_REQUEST"):
            m=REQUEST.fullmatch(s)
            if m and int(m[4])>0:
                self.with_rounds+=1
        return super().consume(s)

    def record(self,s):
        auto=AUTO.fullmatch(s)
        if auto:
            enabled,flash,top,guard=map(int,auto.groups())
            if self.auto or (enabled and top not in (2,3)) or (guard and not flash):
                self.issues.add("INVALID_AUTO")
            else:
                self.auto=dict(eligible=bool(enabled),flash=bool(flash),maximum=top,clone_guard=bool(guard))
            return
        sample=SAMPLE.fullmatch(s)
        if sample:
            d,n=int(sample[1]),int(sample[2])
            rate,ms=float(sample[3]),float(sample[4])
            if (not self.auto or not self.auto["eligible"] or d>self.auto["maximum"]
                    or not 1<=n<=24 or min(rate,ms)<=0):
                self.issues.add("INVALID_AUTO_SAMPLE")
            else:
                self.latest[d]=dict(samples=n,tokens_s=rate,ms=ms)
            return
        sc=SCORE.fullmatch(s)
        score=sc or SCORE_RUN.fullmatch(s)
        mc=MASK.fullmatch(s)
        mask=mc or MASK_RUN.fullmatch(s)
        if score:
            key=tuple(map(int,score.groups()[:3]))
            if key[1]>47 or (sc and not 8192<=int(sc[4])<=65536):
                self.issues.add("INVALID_SCORE")
                return
            equal=sc and sc[5]=="1"
        elif mask:
            key=(int(mask[1]),)
            equal=mc and mc[2]==mc[3]=="1"
        else:
            self.issues.add("INVALID_RECORD")
            return
        if sc or mc:
            if key in self.checks:
                self.issues.add("REPEATED_PROBE")
            self.checks[key]=equal
            if not equal:
                self.issues.add("SCORE_MISMATCH" if sc else "MASK_MISMATCH")
        elif not self.checks.get(key) or key in self.used:
            self.issues.add("UNVERIFIED_OR_DUPLICATE_RUN")
        else:
            self.used.add(key)

    def summary(self,mixed=False):
        result=super().summary(mixed)
        families={k[0] for k in self.probes}|{k[0] for k in self.checks if len(k)==3}
        if len(families)>1:
            result["issues"]=sorted(set(result["issues"])|{"MIXED_FAMILIES"})
            result["state"]="REVIEW_REQUIRED"
        result.update(profile="auto-mtp" if self.profile else None,auto=self.auto,
                      latest_depth_samples=self.latest.copy(),score_checks=sum(len(k)==3 for k in self.checks),
                      score_runs=sum(len(k)==3 for k in self.used),
                      mask_checks=sorted(k[0] for k in self.checks if len(k)==1),
                      mask_runs=sorted(k[0] for k in self.used if len(k)==1),
                      ms_per_round=self.usec/(1000*self.rounds) if self.with_rounds==self.requests>0 else None)
        return result
