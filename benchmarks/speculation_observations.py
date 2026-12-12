"""Separate normal-log speculation counter observations without request attribution."""
from collections import Counter
CATEGORIES=("POSITIVE_DRAFT_COUNTER","ZERO_DRAFT_POSITIVE_VERIFY_COUNTER","ZERO_DRAFT_ZERO_VERIFY_COUNTER")

def category(row):
    if row["drafted"]>0:return CATEGORIES[0]
    if row["verifies"]>0:return CATEGORIES[1]
    return CATEGORIES[2]

def ratio(n,d,scale=1):
    return scale*n/d if d else None

class SpeculationObservations:
    def __init__(self):
        self.buckets={}
    def consume(self,key,row):
        if key not in ("runtime.request","runtime.progress"):return
        kind="final" if key=="runtime.request" else "progress"
        label=category(row)
        for scope in ("all","target_context_end") if 190000<=row["ctx"]<=210000 else ("all",):
            b=self.buckets.setdefault((scope,kind,label),Counter())
            b["markers"]+=1
            if row["accepted"]>0:b["positive_accepted_markers"]+=1
            if kind=="progress":
                # Only window quantities additive. Draft/accept/verify are cumulative.
                b["tokens"]+=row["window_tokens"]
                b["us"]+=row["window_us"]
                for goal in (50,60,80):
                    if row["window_tokens"]*1000000>=goal*row["window_us"]:
                        b["at_"+str(goal)]+=1
            else:
                for k in ("drafted","accepted","verifies"):b[k]+=row[k]
                if row["gen_ms"]>0:
                    b["tokens"]+=max(0,row["gen"]-1)
                    b["us"]+=round(row["gen_ms"]*1000)
    def summary(self):
        def bucket(scope,kind,label):
            b=self.buckets.get((scope,kind,label),Counter())
            row=dict(markers=b["markers"],positive_accepted_markers=b["positive_accepted_markers"],
                     timed_output_tokens=b["tokens"],elapsed_us=b["us"],weighted_tps=ratio(b["tokens"],b["us"],1e6))
            if kind=="progress":row["threshold_marker_counts"]={str(g):b["at_"+str(g)] for g in (50,60,80)}
            else:row.update(drafted=b["drafted"],accepted=b["accepted"],verifies=b["verifies"],
                            acceptance=ratio(b["accepted"],b["drafted"]))
            return row
        return dict(schema=1,
            **{scope:{kind:{label:bucket(scope,kind,label) for label in CATEGORIES}
                      for kind in ("progress","final")} for scope in ("all","target_context_end")},
            proposer_identity="NOT_ESTABLISHED",controlled_comparison="NOT_ESTABLISHED",
            limitations=["Draft and verify counters in progress markers are cumulative request values, not window deltas.",
                         "Positive draft count does not prove that the window itself used speculation or identify the proposer.",
                         "Zero draft/verify counters do not establish AR-only configuration.",
                         "Final and progress populations are separate; repeated/copied logs can duplicate events.",
                         "Context filter is ending occupied count, not matched context or controlled A/B."])
