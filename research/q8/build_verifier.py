"""Build synthetic research probe with exact pinned recipe environment only."""
import argparse
import importlib.util
from pathlib import Path
import subprocess
import sys

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recipe",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    root=a.recipe.resolve()
    spec=importlib.util.spec_from_file_location("q4r_probe_bootstrap",root/"bootstrap/bootstrap.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    env=m.build_env()
    sdk=Path(env["ROCM_PATH"])
    ninja=root/"toolchain/ninja.exe"
    compiler=sdk/"lib/llvm/bin/clang++.exe"
    out=a.out.resolve()
    if out.exists():raise FileExistsError("new research build directory required")
    subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/"dense_q8"/"extract_helpers.py"),str(out/"generated")],check=True)
    subprocess.run(["cmake","-S",str(Path(__file__).resolve().parent),"-B",str(out),"-G","Ninja",
                    "-DCMAKE_MAKE_PROGRAM="+str(ninja),"-DCMAKE_CXX_COMPILER="+compiler.as_posix(),
                    "-DCMAKE_PREFIX_PATH="+(sdk/"lib/cmake").as_posix(),
                    "-DCMAKE_CXX_FLAGS=--rocm-device-lib-path="+(sdk/"lib/llvm/amdgcn/bitcode").as_posix(),
                    "-DCMAKE_BUILD_TYPE=Release","-DQ4R_GENERATED_DIR="+(out/"generated").as_posix()],env=env,check=True)
    subprocess.run(["cmake","--build",str(out),"--target","q4r-q8-verifier-probe","q4r-q8-lane-probe"],env=env,check=True)
    print("Q4R_Q8_VERIFIER_COMPILE PASS physical_gpu=NOT_RUN")

if __name__=="__main__":main()
