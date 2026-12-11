"""Stage exact hybrid research only in a clean disposable locked checkout."""
import argparse
import json
from pathlib import Path
import shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"suffix_proposer"))
from stage_candidate import blob, ENGINE_BLOB, transform, git, once

HERE=Path(__file__).resolve().parent
RESEARCH=HERE.parent
FILES={
    "suffix_proposer":("suffix_index.hpp","compact_index.hpp","draft_boundary.hpp"),
    "suffix_adaptive":("adaptive.hpp",),
    "suffix_flat":("bounded_flat.hpp","bounded_last.hpp","hybrid_boundary.hpp"),
}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    root=p.parse_args().engine.resolve()
    lock=json.loads((RESEARCH.parent/"source-lock.json").read_text())
    if git(root,"rev-parse","HEAD")!=lock["engine"]["commit"] or git(root,"status","--porcelain"):
        raise ValueError("require clean exact engine checkout")
    common=root/"common";spec=common/"speculative.cpp";cm=common/"CMakeLists.txt"
    raw=spec.read_bytes();raw_cm=cm.read_bytes()
    if blob(raw)!=ENGINE_BLOB or blob(raw_cm)!="2b307c59d32dce12cebfd181879ba59897b4b533":
        raise ValueError("source drift")
    s=transform(raw).decode("utf-8")
    s=once(s,'#include "q4r_suffix/draft_boundary.hpp"','#include "q4r_suffix/suffix_flat/hybrid_boundary.hpp"')
    if s.count("q4r::DraftBoundary")!=2:raise ValueError("candidate class drift")
    s=s.replace("q4r::DraftBoundary","q4r::HybridDraftBoundary")
    s=once(s,"Q4R_EXPERIMENTAL_COMPACT_SUFFIX","Q4R_EXPERIMENTAL_HYBRID_SUFFIX")
    s=once(s,"n_seq > 0 && n_seq <= 256","n_seq > 0 && n_seq <= 4")
    s=once(s,"int(config.size_mgram));","int(config.size_mgram), true);")
    target=common/"q4r_suffix";target.mkdir()
    for folder,names in FILES.items():
        dest=target/folder;dest.mkdir()
        for name in names:shutil.copyfile(RESEARCH/folder/name,dest/name)
    shutil.copyfile(HERE/"linked_smoke.cpp",target/"linked_hybrid.cpp")
    spec.write_bytes(s.encode("utf-8"))
    cm.write_bytes(raw_cm+b'\nadd_executable(q4r-hybrid-linked q4r_suffix/linked_hybrid.cpp)\ntarget_link_libraries(q4r-hybrid-linked PRIVATE llama-common)\ntarget_compile_features(q4r-hybrid-linked PRIVATE cxx_std_17)\n')
    print("Q4R_HYBRID_LINK_STAGE PASS default=OFF research_only=1")
if __name__=="__main__":main()
