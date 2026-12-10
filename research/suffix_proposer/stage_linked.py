"""Add a model-free linked test target to a separately staged candidate only."""
import argparse
from pathlib import Path
import shutil
import subprocess
from stage_candidate import blob, ENGINE_BLOB, transform, HERE
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    a=p.parse_args()
    root=a.engine.resolve()
    common=root/"common"
    cm=common/"CMakeLists.txt"
    original=subprocess.check_output(["git","-C",str(root),"show","HEAD:common/speculative.cpp"])
    if blob(original)!=ENGINE_BLOB or (common/"speculative.cpp").read_bytes()!=transform(original):
        raise ValueError("require separately staged exact compact candidate")
    raw=cm.read_bytes()
    if blob(raw)!="2b307c59d32dce12cebfd181879ba59897b4b533":
        raise ValueError("common CMake drift")
    dst=common/"q4r_suffix/linked_smoke.cpp"
    if dst.exists():raise ValueError("smoke already staged")
    shutil.copyfile(HERE/"linked_smoke.cpp",dst)
    cm.write_bytes(raw+b'\nadd_executable(q4r-suffix-linked q4r_suffix/linked_smoke.cpp)\ntarget_link_libraries(q4r-suffix-linked PRIVATE llama-common)\ntarget_compile_features(q4r-suffix-linked PRIVATE cxx_std_17)\n')
    print("Q4R_SUFFIX_LINK_STAGE PASS research_only=1")
if __name__=="__main__":main()
