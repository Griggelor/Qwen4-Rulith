"""Bounded HC late-tail launch/check/dependency observations, not device evidence."""
import argparse,json,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
TAIL=r"E=(2048|2560) T=([1-8]) K=([28])"
LAUNCH=re.compile(r"Q4R_HC_LATE_TAIL_NATIVE schema=1 launched=1 "+TAIL)
CHECK=re.compile(r"Q4R_HC_LATE_TAIL_NATIVE_CHECK schema=1 pass=1 "+TAIL)
DEP=re.compile(r"Q4R_HC_LATE_TAIL_DEP schema=1 registered=2 "+TAIL)

class HcLateTailEvidence:
    def __init__(self):
        self.launched=set();self.checked=set();self.registered=set()
    def consume(self,line):
        if not line.startswith(("Q4R_HC_LATE_TAIL_NATIVE","Q4R_HC_LATE_TAIL_DEP")):return False
        for pattern,rows in ((LAUNCH,self.launched),(CHECK,self.checked),(DEP,self.registered)):
            m=pattern.fullmatch(line)
            if m:
                key=tuple(map(int,m.groups()))
                if key in rows:raise ValueError("duplicate bounded HC late-tail observation")
                rows.add(key)
                return True
        raise ValueError("malformed or failed HC late-tail observation")
    def summary(self):
        if self.checked-self.launched:raise ValueError("HC late-tail check without launch")
        def geometry(key):
            e,t,k=key
            return dict(embedding=e,tokens=t,picks=k)
        cells=[dict(**geometry(key),bitwise_check_observed=key in self.checked)
               for key in sorted(self.launched)]
        return dict(schema=1,state="CHECK_OBSERVATIONS_REQUIRE_REVIEW" if self.checked else
                    "LAUNCH_ONLY_OBSERVED" if self.launched else
                    "DEPENDENCY_ONLY_OBSERVED" if self.registered else "NO_OBSERVATION",
                    launched_geometries=len(self.launched),checked_geometries=len(self.checked),
                    registered_geometries=len(self.registered),dependency_cells=[geometry(k) for k in sorted(self.registered)],
                    cells=cells,physical_gpu="NOT_ESTABLISHED",timing_gain="NOT_ESTABLISHED",
                    limitations=["Bounded first H/T/K samples; not per-layer or per-call launch count.",
                                 "Two allocation dependency registrations are not a kernel launch or proof of disjoint GPU allocation.",
                                 "Same geometry across registration and launch is not causal evidence.",
                                 "No timing, HC output/state, model or production promotion inferred."])
def parse(lines):
    evidence=HcLateTailEvidence()
    for line in lines:
        i=line.find("Q4R_")
        if i>=0:evidence.consume(line[i:].strip())
    return evidence.summary()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=summarize_file(a.log,parse);require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
