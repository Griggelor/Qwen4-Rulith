"""Bounded allocation API observations, not allocator accounting or hardware proof."""
import argparse,json,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
ROUTES=("device_ok","device_error","managed_ok","managed_error","managed_unsupported",
        "fallback_device_ok","fallback_device_error","legacy_pool_reuse","legacy_pool_new",
        "backend_device_buffer","vmm_growth","pinned_disabled","pinned_ok","pinned_error",
        "pageable_ok","pageable_error","register_ok","register_error")
BANDS=((0,1<<20),(1<<20,16<<20),(16<<20,128<<20),(128<<20,1<<30),(1<<30,None))
MARKER=re.compile(r"Q4R_FABRIC_ALLOC schema=1 route=([a-z_]+) band=([0-4])")
class FabricAllocEvidence:
    def __init__(self):self.observed=set()
    def consume(self,line):
        if not line.startswith("Q4R_FABRIC_ALLOC"):return False
        m=MARKER.fullmatch(line)
        if not m or m.group(1) not in ROUTES:raise ValueError("invalid bounded allocation observation")
        key=(m.group(1),int(m.group(2)))
        if key in self.observed:raise ValueError("duplicate bounded allocation observation")
        self.observed.add(key)
        return True
    def summary(self):
        return dict(schema=1,state="ALLOCATION_API_OBSERVATIONS_ONLY" if self.observed else "NO_OBSERVATION",
                    observed_route_bands=len(self.observed),
                    cells=[dict(route=route,band=band,lower_bytes_inclusive=max(1,BANDS[band][0]),
                                upper_bytes_exclusive=BANDS[band][1])
                           for route,band in sorted(self.observed)],
                    physical_residency="NOT_ESTABLISHED",physical_gpu="NOT_ESTABLISHED",
                    bandwidth="NOT_ESTABLISHED",
                    limitations=["One observation per API outcome and size band, not allocation counts or live bytes.",
                                 "Routes overlap; no totals, correlation, or causal sequence inferred.",
                                 "API success does not establish physical location, MALL residency, coherence or zero copy.",
                                 "An absent marker does not establish a disabled, unavailable or unused route.",
                                 "Instrumented research logs are not qualified timing or production evidence."])
def parse(lines):
    evidence=FabricAllocEvidence()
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
