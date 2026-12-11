"""Strict numeric schema-2/3 ordinary direct-scan observation report.

One process per log. This is coverage evidence, not execution authenticity,
timing or release qualification. Never retain raw input or paths.
"""
import argparse,json,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion

FIELDS=("family","K","M","tokens","capacity","mode","channels","experts","picks","ids_stride","key")
TAIL=r"family=([01]) K=([0-9]{1,4}) M=([0-9]{1,4}) tokens=([2-8]) capacity=([248]) mode=([012]) channels=(1|8|10) experts=(256|512) picks=(8|10) ids_stride=([0-9]{1,10}) key=([0-9]{1,5})"
LAUNCH=re.compile(r"Q4R_Q8_DIRECT_SCAN schema=([23]) launched=1 "+TAIL)
CHECK2=re.compile(r"Q4R_Q8_DIRECT_SCAN_CHECK schema=(2) pass=1 "+TAIL)
CHECK3=re.compile(r"Q4R_Q8_DIRECT_SCAN_CHECK schema=(3) pass=1 planner=1 output=1 "+TAIL)

def geometry_key(f,k,m,t,c,mode,ch,e,p):
    narrow=2 if t==2 else 4 if t<=4 else 8
    if not (2<=t<=8 and c in (narrow,8) and mode in (0,1,2)):
        raise ValueError("invalid width/capacity/mode")
    if f==1:
        if (e,p)!=(512,10) or mode!=0 or c!=narrow:
            raise ValueError("invalid Flash direct-scan geometry")
        g={(2560,640):113,(640,2560):114}.get((k,m),-1)
    elif f==0:
        if (e,p)!=(256,8) or (mode!=0 and ch!=1):
            raise ValueError("invalid Qwen direct-scan geometry")
        if k==2048 and 256<=m<=2048 and m%32==0:g=(m-256)//32
        elif m==2048 and 256<=k<2048 and k%32==0:g=57+(k-256)//32
        else:g=-1
    else:raise ValueError("unknown direct-scan family")
    if g<0 or ch not in (1,p):
        raise ValueError("invalid matrix/channel geometry")
    return ((((g*2+int(ch!=1))*7+t-2)*3+{2:0,4:1,8:2}[c])*3+mode)

class DirectScanEvidence:
    """Bounded numeric state for both strict report and ordinary-log intake."""
    def __init__(self):
        self.schema=None
        self.launched={}
        self.checked={}

    def consume(self,line):
        if line.startswith("Q4R_Q8_EXPERT_REUSE_CHECK mismatch"):
            raise ValueError("native output parity failure observed")
        if not line.startswith("Q4R_Q8_DIRECT_SCAN"):return False
        m=LAUNCH.fullmatch(line)
        if m is not None:rows=self.launched
        else:
            m=CHECK3.fullmatch(line) or CHECK2.fullmatch(line)
            rows=self.checked
        if m is None:raise ValueError("malformed, legacy or failure direct-scan marker")
        version,*values=map(int,m.groups())
        f,k,n,t,c,mode,ch,e,p,stride,key=values
        if self.schema is not None and version!=self.schema:
            raise ValueError("mixed direct-scan schemas/processes")
        if not p<=stride<=2147483647 or key!=geometry_key(f,k,n,t,c,mode,ch,e,p):
            raise ValueError("direct-scan key/stride mismatch")
        if key in rows:raise ValueError("duplicate bounded direct-scan key; require separate process log")
        self.schema=version
        rows[key]=dict(zip(FIELDS,values))
        return True

    def summary(self):
        if set(self.checked)-set(self.launched):raise ValueError("check without matching launch sample")
        # Keys encode all non-stride geometry. Different first-sample stride
        # values are legitimate; do not imply stride coverage or a call count.
        cells=[]
        for key in sorted(self.launched):
            row=self.launched[key]
            check=self.checked.get(key)
            cells.append(dict(row,output_check_observed=check is not None,
                planner_check_observed=check is not None and self.schema==3,
                checked_ids_stride_sample=check["ids_stride"] if check else None))
        return dict(schema=1,marker_schema=self.schema,
            state="CHECK_OBSERVATIONS_REQUIRE_REVIEW" if self.checked else
                "LAUNCH_ONLY_OBSERVED" if self.launched else "NO_OBSERVATION",
            launched_geometries=len(self.launched),output_checked_geometries=len(self.checked),
            planner_checked_geometries=len(self.checked) if self.schema==3 else 0,
            cells=cells,physical_gpu="NOT_ESTABLISHED",timing_gain="NOT_ESTABLISHED",
            limitations=["Bounded first samples per geometry, not call count or a stride census.",
                "A launch marker is not device execution; a check marker is a reported comparison, not authenticated hardware evidence.",
                "Schema 2 reports native output check only; schema 3 reports both exact planner jobs and native output check.",
                "No marker does not establish fallback or disabled configuration; no timing, replay or production promotion inferred."])

def parse(lines):
    evidence=DirectScanEvidence()
    for line in lines:
        # Match the ordinary support report's logger-prefix contract.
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
