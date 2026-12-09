"""Sanitize pinned STRIX_GPU_TIMELINE tables, without storing raw tensor names.

Instrumented graph intervals, not isolated kernel times or production throughput.
Window means are weighted by sampled graph count; unknown operations grouped.
"""
import collections
import re

INT=r"[0-9]{1,10}"
D1=r"-?[0-9]{1,10}\.[0-9]"
D2=r"-?[0-9]{1,10}\.[0-9]{2}"
HEADER=re.compile(r"\[("+INT+r") rows(?:, ([AB]))?\] ("+INT+r") graphs, a graph: span ("+INT+
                  r") us, dispatches ("+INT+r"), their sum (-?"+INT+r") us, timestamp cost ("+D2+r") us each$")
ROW=re.compile(r"(.{1,440}?)\s+("+INT+r") x\s+("+D1+r") us\s+("+D2+r") us each\s+("+D1+r")%$")
OP=re.compile(r"([A-Z0-9_]+)(?::[A-Za-z0-9_]+)?@([0-9]{1,12})/(-?[0-9]{1,12})(?:\s|$)")
# These labels are fixed, no raw names or unknown op names leave the parser.
OP_GROUPS={
    "TOP_K":"topk","ARGSORT":"sort","MUL_MAT_ID":"routed_matmul","MUL_MAT":"dense_matmul",
    "FLASH_ATTN_EXT":"attention","GET_ROWS":"gather","SET_ROWS":"scatter","CPY":"copy","CONT":"copy",
    "GATED_DELTA_NET":"gdn","SSM_CONV":"ssm","SSM_SCAN":"ssm","ROPE":"rope","RMS_NORM":"norm",
    "NORM":"norm","GROUP_NORM":"norm","SOFT_MAX":"softmax","TOP_K_MASK":"attention_mask",
    "LIGHTNING_INDEXER":"indexer","QSA_PACK":"qsa_pack","MUL_MAT_HAD":"dense_matmul",
    "DSV4_HC_COMB":"hyperconnection","DSV4_HC_PRE":"hyperconnection","DSV4_HC_POST":"hyperconnection",
}
def category(key):
    m=OP.match(key)
    if not m:return "other"
    return OP_GROUPS.get(m[1],"other")

def row_band(rows):
    if rows<=8:return str(rows)
    for b in (16,32,64,128,256,512,1024,2048,8192):
        if rows<=b:return "up_to_"+str(b)
    return "above_8192"

class TimelineEvidence:
    def __init__(self):
        self.current=None
        self.accepted=0
        self.rejected=0
        self.orphans=0
        self.groups=collections.defaultdict(lambda:dict(windows=0,graphs=0,span_us=0,
                              corrected_sum_us=0,dispatches=0,timestamp_cost_us=0,
                              ops=collections.defaultdict(collections.Counter)))

    def finish(self):
        w=self.current
        self.current=None
        if w is None:return
        # The upstream printf rounds class mean counts to whole numbers
        # and class time to 0.1 us, graph totals to whole microseconds.
        if (w["invalid"] or not w["classes"] or
            abs(w["counts"]-w["dispatches"])>0.5*w["classes"]+1 or
            abs(w["time"]-w["sum"])>0.05*w["classes"]+0.51):
            self.rejected+=1;return
        g=w["graphs"]
        bucket=self.groups[row_band(w["rows"])+":"+w["side"]]
        bucket["windows"]+=1;bucket["graphs"]+=g
        bucket["span_us"]+=g*w["span"];bucket["corrected_sum_us"]+=g*w["sum"]
        bucket["dispatches"]+=g*w["dispatches"];bucket["timestamp_cost_us"]+=g*w["overhead"]
        for op,values in w["ops"].items():
            bucket["ops"][op]["corrected_us"]+=g*values["us"]
            bucket["ops"][op]["approx_dispatches"]+=g*values["count"]
        self.accepted+=1

    def consume(self,line):
        i=line.find("GPU_TIMELINE:")
        if i<0:return
        s=line[i+len("GPU_TIMELINE:"):].strip()
        m=HEADER.fullmatch(s)
        if m:
            self.finish()
            rows,side,graphs,span,dispatches,total,overhead=m.groups()
            rows,graphs,span,dispatches,total=map(int,(rows,graphs,span,dispatches,total))
            overhead=float(overhead)
            valid=0<rows<=2**31-1 and 0<graphs<=2**31-1 and 0<span and 0<dispatches<=32766 and total>0 and overhead>=0
            self.current=dict(rows=rows,side=side or "unlabelled",graphs=graphs,span=span,
                              dispatches=dispatches,sum=total,overhead=overhead,invalid=not valid,
                              classes=0,counts=0,time=0.,ops=collections.defaultdict(collections.Counter))
            return
        if s.startswith("["):
            self.finish();self.rejected+=1;return
        w=self.current
        if w is None:self.orphans+=1;return
        m=ROW.fullmatch(s)
        if not m or w["classes"]>=32766:
            w["invalid"]=True;return
        key,count,us,each,pct=m.groups()
        count=int(count);us=float(us)
        if count>w["dispatches"]:
            w["invalid"]=True;return
        w["classes"]+=1;w["counts"]+=count;w["time"]+=us
        c=w["ops"][category(key)]
        c["us"]+=us;c["count"]+=count

    def summary(self):
        self.finish()
        result={}
        for key,b in sorted(self.groups.items()):
            g=b["graphs"];total=b["corrected_sum_us"]
            result[key]=dict(windows=b["windows"],graphs=g,
                  mean_graph_span_us=b["span_us"]/g,mean_corrected_sum_us=total/g,
                  mean_dispatches=b["dispatches"]/g,mean_timestamp_cost_us=b["timestamp_cost_us"]/g,
                  categories=[dict(category=k,weighted_us_per_graph=v["corrected_us"]/g,
                            share_of_corrected_sum_pct=100*v["corrected_us"]/total,
                            approx_dispatches_per_graph=v["approx_dispatches"]/g)
                        for k,v in sorted(b["ops"].items(),key=lambda kv:-kv[1]["corrected_us"])])
        return dict(accepted_windows=self.accepted,rejected_windows=self.rejected,orphan_rows=self.orphans,
                    groups=result,limitations=[
                    "Only pinned GPU_TIMELINE table format; completeness inferred from rounded count/time totals, not cryptographic proof.",
                    "Sampled instrumented GPU graph intervals, overhead-subtracted; negative class intervals retained.",
                    "First op of fused chain determines category; rows are first graph node rows, not generated tokens or occupied context.",
                    "Target/draft/prefill graph identities not established; row/side groups may mix graphs. No throughput inference.",
                    "Weighted by sampled graph count, no raw tensor names, paths, graph addresses, prompts or output."])
