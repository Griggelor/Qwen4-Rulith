"""Add an independent trace replay target after exact Test18 hybrid composition."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
RESEARCH=HERE.parent
SPEC="545a779dc83f0bcc13c3a0f2149c2d6fff5ba8c237310f2b615446eaeefaef66"
CMAKE="82890276113454482dbfc67429a94ac6db2b269286365539c8e662efd5ce80eb"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    tree=p.parse_args().engine.resolve()
    subprocess.run([sys.executable,str(RESEARCH/"suffix_test18_integration/stage_test18.py"),
                    "--engine",str(tree)],check=True)
    spec=tree/"common/speculative.cpp"
    cmake=tree/"common/CMakeLists.txt"
    target=tree/"common/q4r_suffix/linked_trace.cpp"
    if digest(spec)!=SPEC or digest(cmake)!=CMAKE or target.exists():
        raise ValueError("exact qualified Test18 hybrid composition required")
    with target.open("xb") as f:
        f.write((HERE/"linked_trace.cpp").read_bytes())
    with cmake.open("ab") as f:
        f.write(b"\nadd_executable(q4r-hybrid-trace q4r_suffix/linked_trace.cpp)\n"
                b"target_link_libraries(q4r-hybrid-trace PRIVATE llama-common)\n"
                b"target_compile_features(q4r-hybrid-trace PRIVATE cxx_std_17)\n")
    if digest(spec)!=SPEC:
        raise ValueError("unexpected speculative source mutation")
    subprocess.run(["git","-C",str(tree),"diff","--check","--","common/speculative.cpp","common/CMakeLists.txt"],check=True)
    print("Q4R_SUFFIX_TRACE_STAGE PASS composition_unchanged=1 research_only=1 physical_gpu=NOT_RUN")

if __name__=="__main__":main()
