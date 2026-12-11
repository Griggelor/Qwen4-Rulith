"""Compose exact prior linked hybrid experiment with the reviewed Test18 chain.

Only in a clean disposable locked checkout. Admit the single reviewed file
overlap only with exact disjoint region and reverse proofs. No production source/policy changes.
"""
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"research/expert_plan_integration"))
from stage import SPECS,pinned,replay,digest

REVIEWED={
    "research/suffix_flat/stage_hybrid.py":"dd6e3429f16a30c000a6290f171565f3c921060f",
    "research/suffix_proposer/stage_candidate.py":"47bac991f34b29e8b56be8799f22d84615cd8ef9",
    "research/suffix_proposer/suffix_index.hpp":"f2d8d1af54057c43e1d26a4d5c1e4e02d308f184",
    "research/suffix_proposer/compact_index.hpp":"5c20bf9e30049f676b44902103471240c188dbce",
    "research/suffix_proposer/draft_boundary.hpp":"67ec72077ae8f2e31ed27685372c7507913e8a76",
    "research/suffix_adaptive/adaptive.hpp":"9f68f247b38685a345c580537fed5c6e4c4e2a4d",
    "research/suffix_flat/bounded_flat.hpp":"aeb146943968d82c8e558ed0685f7ddc3907d567",
    "research/suffix_flat/bounded_last.hpp":"56ff449e9529a24a8fee66ef81c60d84a9db4da9",
    "research/suffix_flat/hybrid_boundary.hpp":"4af6a55af3ad08f2aece1a893f32ca0e3e22addc",
    "research/suffix_flat/linked_smoke.cpp":"550e6c1930fc4857a1e4e1809df9e1d71ecb3e1c",
    "research/suffix_flat/linked_report.py":"82cfa7b11ec1cf109755f573cfa5874f814d80a0",
}
TRACKED={"common/speculative.cpp","common/CMakeLists.txt"}
SPEC="common/speculative.cpp"
CMAKE="common/CMakeLists.txt"
POST_SPEC="331bdc072699fc293f8cc277ce11cbf351b3b3942c8b1d47e8951da494eaa4c9"
OLD_INCLUDE=b'#include "ngram-mod.h"'
NEW_INCLUDE=OLD_INCLUDE+b'\n#include "q4r_suffix/suffix_flat/hybrid_boundary.hpp"\n#include <cstdlib>'
SIMPLE=b"struct common_speculative_impl_ngram_simple :"
NEXT=b"struct common_speculative_impl_ngram_map_k :"

def once_bytes(data,old,new):
    if not old or old==new or data.count(old)!=1:
        raise ValueError("ambiguous or unchanged composition anchor")
    return data.replace(old,new,1)

def body(data):
    if data.count(SIMPLE)!=1 or data.count(NEXT)!=1:raise ValueError("ngram class anchor drift")
    a=data.index(SIMPLE);b=data.index(NEXT)
    if a>=b:raise ValueError("ngram class order")
    return data[a:b]

def compose(base,hybrid,post):
    """Prove that the prior hybrid modifies only two exact, unchanged regions."""
    old,new=body(base),body(hybrid)
    if once_bytes(once_bytes(base,old,new),OLD_INCLUDE,NEW_INCLUDE)!=hybrid:
        raise ValueError("qualified hybrid changed unexpected source region")
    if body(post)!=old or post.count(OLD_INCLUDE)!=1:
        raise ValueError("Test18 changed hybrid-owned region")
    final=once_bytes(once_bytes(post,old,new),OLD_INCLUDE,NEW_INCLUDE)
    if once_bytes(once_bytes(final,NEW_INCLUDE,OLD_INCLUDE),new,old)!=post:
        raise ValueError("composition reverse proof failed")
    return final

def snapshot(tree):
    files=TRACKED|{p.relative_to(tree).as_posix() for p in (tree/"common/q4r_suffix").rglob("*") if p.is_file()}
    if len(files)!=10:raise ValueError("unexpected linked hybrid payload")
    return {p:digest((tree/p).read_bytes()) for p in sorted(files)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    tree=p.parse_args().engine.resolve()
    for path,sha in REVIEWED.items():pinned(path,sha)
    targets={name:json.loads((ROOT/"instrumentation"/name).read_bytes())["source"] for name in SPECS.values()}
    overlaps={name:target for name,target in targets.items()
              if target in TRACKED or target.startswith("common/q4r_suffix/")}
    # File-level overlap was correctly rejected by the initial experiment.
    # Admit only the reviewed mtp_history patch, subject to exact region
    # independence and reverse proof below, never a generic fuzzy merge.
    if overlaps!={"mtp_history.json":SPEC}:
        raise ValueError("unexpected hybrid/Test18 patch ownership overlap")
    base={p:(tree/p).read_bytes() for p in TRACKED}
    subprocess.run([sys.executable,str(ROOT/"research/suffix_flat/stage_hybrid.py"),"--engine",str(tree)],check=True)
    changed=set(subprocess.check_output(["git","-C",str(tree),"diff","--name-only"],text=True).splitlines())
    if changed!=TRACKED:raise ValueError("unexpected tracked hybrid mutation")
    before=snapshot(tree)
    hybrid={p:(tree/p).read_bytes() for p in TRACKED}
    # Restore only the two disposable tracked files to their exact original
    # bytes; keep separately pinned headers. Replay the entire reviewed
    # Test18 chain unchanged, including mtp_history.
    for p in TRACKED:(tree/p).write_bytes(base[p])
    replay(tree)
    post=(tree/SPEC).read_bytes()
    if digest(post)!=POST_SPEC or (tree/CMAKE).read_bytes()!=base[CMAKE]:
        raise ValueError("unexpected exact post-Test18 common source")
    final=compose(base[SPEC],hybrid[SPEC],post)
    (tree/SPEC).write_bytes(final)
    (tree/CMAKE).write_bytes(hybrid[CMAKE])
    after=snapshot(tree)
    if after!={**before,SPEC:digest(final)}:
        raise ValueError("composition changed unrelated hybrid payload")
    actual=set(subprocess.check_output(["git","-C",str(tree),"diff","--name-only"],text=True).splitlines())
    if not TRACKED<=actual or actual-(TRACKED|set(targets.values())):
        raise ValueError("unexpected replay mutation")
    print("Q4R_TEST18_HYBRID_STAGE PASS patches="+str(len(SPECS))+
          " pinned_research="+str(len(REVIEWED))+" payload="+str(len(after))+
          " overlap=1 region_roundtrip=PASS"+
          " original_hybrid_sha256="+before[SPEC]+
          " test18_sha256="+digest(post)+" composed_sha256="+after[SPEC]+
          " common_cmake_sha256="+after[CMAKE]+
          " default=OFF physical_gpu=NOT_RUN",flush=True)
if __name__=="__main__":main()
