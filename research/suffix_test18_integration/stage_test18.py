"""Compose exact prior linked hybrid experiment with the reviewed Test18 chain.

Only in a clean disposable locked checkout. Reject overlap with the reviewed
patch inventory before either mutation. No production source/policy changes.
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

def snapshot(tree):
    files=TRACKED|{p.relative_to(tree).as_posix() for p in (tree/"common/q4r_suffix").rglob("*") if p.is_file()}
    if len(files)!=10:raise ValueError("unexpected linked hybrid payload")
    return {p:digest((tree/p).read_bytes()) for p in sorted(files)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    tree=p.parse_args().engine.resolve()
    for path,sha in REVIEWED.items():pinned(path,sha)
    targets={json.loads((ROOT/"instrumentation"/name).read_bytes())["source"] for name in SPECS.values()}
    if any(t in TRACKED or t.startswith("common/q4r_suffix/") for t in targets):
        raise ValueError("hybrid/Test18 patch ownership overlap; no staged mutation")
    # Use the already qualified implementation unchanged, including its
    # exact clean upstream and common-source blob checks.
    subprocess.run([sys.executable,str(ROOT/"research/suffix_flat/stage_hybrid.py"),"--engine",str(tree)],check=True)
    changed=set(subprocess.check_output(["git","-C",str(tree),"diff","--name-only"],text=True).splitlines())
    if changed!=TRACKED:raise ValueError("unexpected tracked hybrid mutation")
    before=snapshot(tree)
    replay(tree)
    if snapshot(tree)!=before:raise ValueError("Test18 replay mutated independent hybrid payload")
    actual=set(subprocess.check_output(["git","-C",str(tree),"diff","--name-only"],text=True).splitlines())
    if not TRACKED<=actual or actual-(TRACKED|targets):raise ValueError("unexpected replay mutation")
    print("Q4R_TEST18_HYBRID_STAGE PASS patches="+str(len(SPECS))+
          " pinned_research="+str(len(REVIEWED))+" payload="+str(len(before))+
          " speculative_sha256="+before["common/speculative.cpp"]+
          " common_cmake_sha256="+before["common/CMakeLists.txt"]+
          " default=OFF physical_gpu=NOT_RUN",flush=True)
if __name__=="__main__":main()
