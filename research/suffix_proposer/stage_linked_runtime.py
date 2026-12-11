"""Stage a model-free research executable with exact CI-qualified runtime files.

Never take engine binaries or the launcher from the reference archive.
No redistribution or operator delivery. This is a CI-only runtime audit.
"""
import json
import shutil
import stat
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"portable"))
from package_portable import ROCM_DLLS, VC, check_pe, entry, safe, verify
from test05_pathfix import open_parent, validate_parent

PIN={"id":16535602272,"run":48810593582,"bytes":149582117,
     "sha256":"4549a53d85957a10fe89d9352a59e0858df80f89db0a0fc5eadb3ad760ae060e",
     "inner":"Qwen4-Rulith_Portable_gfx1151_Test18.zip","test_id":"Test18",
     "state":"PATHFIX_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED"}
DLLS=ROCM_DLLS | VC | {"libomp140.x86_64.dll"}
ENGINE={"llama-server.exe","llama-server-impl.dll","llama.dll","llama-common.dll",
        "ggml.dll","ggml-base.dll","ggml-cpu.dll","ggml-hip.dll","mtmd.dll",
        "q4r-suffix-linked.exe"}

LINKED_EXES={"q4r-suffix-linked.exe","q4r-hybrid-linked.exe"}

def own_binaries(linked_exe):
    if linked_exe not in LINKED_EXES:
        raise ValueError("unapproved research executable")
    return (ENGINE-LINKED_EXES)|{linked_exe}


def runtime_member(rel):
    p=safe(rel)
    if len(p.parts)==2 and p.parts[0]=="hip" and p.name in DLLS:
        return True
    if rel.startswith(("hip/rocblas/library/","hip/hipblaslt/library/")):
        return True
    return rel in (".kpack/blas_lib_gfx1151.kpack",".kpack/solver_lib_gfx1151.kpack")


def stage(archive,build_bin,destination,linked_exe="q4r-suffix-linked.exe"):
    engine=own_binaries(linked_exe)
    if destination.exists():
        raise FileExistsError("new research runtime directory required")
    with tempfile.TemporaryDirectory() as d:
        inner=Path(d)/"parent.zip"
        open_parent(archive,inner,PIN)
        if entry(inner,"reference")["sha256"]!="6097b0fed6ccd376e5c72ea202c939e9f6de6732fe5ca1e5dee0507a420f2005":
            raise ValueError("reference inner ZIP identity mismatch")
        with zipfile.ZipFile(inner) as z:
            _,manifest=validate_parent(z,PIN)
            selected={rel for rel in manifest["files"] if runtime_member(rel)}
            if {f"hip/{n}" for n in DLLS}-selected or not {
                ".kpack/blas_lib_gfx1151.kpack",".kpack/solver_lib_gfx1151.kpack",
                "hip/rocblas/library/gfx1151/TensileLibrary_lazy_gfx1151.dat"} <= selected:
                raise ValueError("incomplete reviewed runtime")
            for name in engine:
                src=build_bin/name
                if not src.is_file() or src.is_symlink():
                    raise ValueError("missing own research binary: "+name)
            destination.mkdir()
            hip=destination/"hip"
            hip.mkdir()
            for name in sorted(engine):
                shutil.copyfile(build_bin/name,hip/name)
            for rel in sorted(selected):
                dest=destination/safe(rel)
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open("xb") as f:f.write(z.read(rel))
                verify(dest.read_bytes(),manifest["files"][rel])
            contract=json.loads(z.read("licenses/original-runtime-contract.json"))
    audit=check_pe(hip,set(contract["external_imports"]))
    for name in engine:
        if entry(hip/name,"own")!=entry(build_bin/name,"own"):
            raise ValueError("own research binary drift")
    print("Q4R_SUFFIX_RESEARCH_RUNTIME PASS "+json.dumps(audit,sort_keys=True),flush=True)
    return hip
