"""Bounded ordinary actual QSA-rank research observations; not a device proof."""
import argparse,json,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion

TAIL=r"blocks=([0-9]{1,5}) queries=([1-8]) band=([0-3])"
LAUNCH=re.compile(r"Q4R_QSA_RANK_NATIVE schema=1 launched=1 "+TAIL)
CHECK=re.compile(r"Q4R_QSA_RANK_NATIVE_CHECK schema=1 pass=1 outputs=4 "+TAIL)

def band(blocks):
    if not 512<=blocks<=65536:raise ValueError("unsupported rank block count")
    return int(blocks>8192)+int(blocks>32768)+int(blocks>50000)

class RankNativeEvidence:
    def __init__(self):
        self.launched={}
        self.checked={}

    def consume(self,line):
        if not line.startswith("Q4R_QSA_RANK_NATIVE"):return False
        m=LAUNCH.fullmatch(line)
        if m is not None:rows=self.launched
        else:m=CHECK.fullmatch(line);rows=self.checked
        if m is None:raise ValueError("malformed or failed QSA rank native marker")
        blocks,queries,b=map(int,m.groups())
        if b!=band(blocks):raise ValueError("rank native block band mismatch")
        key=(b,queries)
        if key in rows:raise ValueError("duplicate bounded rank native sample")
        rows[key]=blocks
        return True

    def summary(self):
        if set(self.checked)-set(self.launched):raise ValueError("rank check without corresponding launch")
        cells=[dict(band=b,queries=q,launch_blocks_sample=self.launched[b,q],
                    check_blocks_sample=self.checked.get((b,q)),
                    four_output_check_observed=(b,q) in self.checked)
               for b,q in sorted(self.launched)]
        return dict(schema=1,state="CHECK_OBSERVATIONS_REQUIRE_REVIEW" if self.checked else
                    "LAUNCH_ONLY_OBSERVED" if self.launched else "NO_OBSERVATION",
                    launched_bands_widths=len(self.launched),checked_bands_widths=len(self.checked),
                    cells=cells,physical_gpu="NOT_ESTABLISHED",timing_gain="NOT_ESTABLISHED",
                    limitations=["First samples per block band/query width; not complete context/stride coverage.",
                                 "No role attribution or actual launch count; absence does not prove fallback.",
                                 "Four-output check is a reported comparison, not authenticated GPU evidence.",
                                 "No timing, graph replay, model or production promotion inferred."])

def parse(lines):
    evidence=RankNativeEvidence()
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
