"""Pinned recipe native HIP linked research build; no portable export."""
import argparse
import importlib.util
import os
from pathlib import Path
import subprocess
from stage_linked_runtime import stage
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recipe",type=Path,required=True)
    p.add_argument("--reference-runtime",type=Path,required=True)
    a=p.parse_args()
    root=a.recipe.resolve()
    spec=importlib.util.spec_from_file_location("pinned",root/"bootstrap/bootstrap.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    original=m.run
    expected=["cmake","--build",m.BUILD,"--target","llama-server","llama-quantize","llama-bench","llama-perplexity"]
    called=False
    def run(cmd,cwd=None,label="",env=None):
        nonlocal called
        if list(cmd)==expected:
            if called or not env:raise RuntimeError("pinned build command drift")
            called=True
            return original(["cmake","--build",m.BUILD,"--target","llama-server","q4r-suffix-linked"],cwd=cwd,label="linked research",env=env)
        if label=="ninja":raise RuntimeError("unexpected build command")
        return original(cmd,cwd=cwd,label=label,env=env)
    m.run=run
    try:m.build()
    finally:m.run=original
    if not called:raise RuntimeError("build not executed")
    print("Q4R_SUFFIX_WINDOWS_BUILD_LINK PASS",flush=True)
    bin=stage(a.reference_runtime.resolve(),Path(m.BUILD)/"bin",root/"research-smoke-runtime")
    # Use only audited app-local runtime and system paths, not compiler PATH.
    from package_portable import smoke_environment
    env=smoke_environment(os.environ)
    env["ROCBLAS_TENSILE_LIBPATH"]=str(bin/"rocblas"/"library"/"gfx1151")
    env.pop("Q4R_EXPERIMENTAL_COMPACT_SUFFIX",None)
    subprocess.run([str(bin/"llama-server.exe"),"--version"],cwd=bin,env=env,check=True)
    print("Q4R_SUFFIX_WINDOWS_SERVER_LINK PASS",flush=True)
    for mode in ("off","on"):
        env["Q4R_EXPERIMENTAL_COMPACT_SUFFIX"]="1" if mode=="on" else "0"
        subprocess.run([str(bin/"q4r-suffix-linked.exe"),mode],cwd=bin,env=env,check=True)
    print("Q4R_SUFFIX_WINDOWS_LINKED PASS physical_gpu=NOT_RUN")
if __name__=="__main__":main()
