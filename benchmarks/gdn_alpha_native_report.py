"""Bounded GDN alpha research dispatch observations; not device or timing proof."""
import argparse,json,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion

TAIL=r"H=(32|48|64) T=([1-8]) N=([12])"
LAUNCH=re.compile(r"Q4R_GDN_ALPHA_NATIVE schema=1 launched=1 "+TAIL)
CHECK=re.compile(r"Q4R_GDN_ALPHA_NATIVE_CHECK schema=1 pass=1 "+TAIL)
DT_DEP=re.compile(r"Q4R_GDN_ALPHA_DT_DEP schema=1 registered=1 H=(32|48|64) T=1 N=1")

class GdnAlphaEvidence:
    def __init__(self):
        self.launched=set()
        self.checked=set()
        self.dt_registered=set()

    def consume(self,line):
        if line.startswith("Q4R_GDN_ALPHA_DT_DEP"):
            m=DT_DEP.fullmatch(line)
            if m is None:raise ValueError("malformed GDN alpha dt registration")
            h=int(m.group(1))
            if h in self.dt_registered:raise ValueError("duplicate bounded GDN alpha dt registration")
            self.dt_registered.add(h)
            return True
        if not line.startswith("Q4R_GDN_ALPHA_NATIVE"):return False
        m=LAUNCH.fullmatch(line)
        if m is not None:rows=self.launched
        else:m=CHECK.fullmatch(line);rows=self.checked
        if m is None:raise ValueError("malformed or failed GDN alpha native marker")
        key=tuple(map(int,m.groups()))
        if key in rows:raise ValueError("duplicate bounded GDN alpha geometry")
        rows.add(key)
        return True

    def summary(self):
        if self.checked-self.launched:raise ValueError("GDN alpha check without launch")
        cells=[dict(heads=h,tokens=t,sequences=n,bitwise_check_observed=(h,t,n) in self.checked)
               for h,t,n in sorted(self.launched)]
        return dict(schema=1,state="CHECK_OBSERVATIONS_REQUIRE_REVIEW" if self.checked else
                    "LAUNCH_ONLY_OBSERVED" if self.launched else
                    "DEPENDENCY_ONLY_OBSERVED" if self.dt_registered else "NO_OBSERVATION",
                    launched_geometries=len(self.launched),checked_geometries=len(self.checked),
                    dt_registered_geometries=len(self.dt_registered),
                    dt_registered_heads=sorted(self.dt_registered),
                    cells=cells,physical_gpu="NOT_ESTABLISHED",timing_gain="NOT_ESTABLISHED",
                    limitations=["First observation per exact H/T/N, not layer, target/draft, call or replay census.",
                                 "Absence does not prove a fallback; unsupported or aliasing graph paths may decline.",
                                 "Reported check uses the original dispatch result; no authenticated physical GPU evidence.",
                                 "Allocation dependency registration is independent of launch; shared geometry is not causal evidence.",
                                 "No timing, recurrent-state parity, model or production promotion inferred."])

def parse(lines):
    evidence=GdnAlphaEvidence()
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
