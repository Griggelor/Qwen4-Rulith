"""HC late shared tail CI-only server --version smoke using exact audited Test18 dependencies.

Derived from the separately qualified direct-scan staging contract; keep that
historical helper unchanged. The only candidate-specific changes are the flag,
marker and limitation below.

Do not take ANY engine binary or PathFix launcher from the reference archive.
No redistribution, model load, HIP execution or portable package.
"""
import json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
from compile_tu import file_record
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"research/suffix_proposer"))
from stage_linked_runtime import PIN,DLLS,runtime_member,ENGINE,LINKED_EXES
from package_portable import check_pe,entry,safe,verify,smoke_environment
from test05_pathfix import open_parent,validate_parent

INNER="6097b0fed6ccd376e5c72ea202c939e9f6de6732fe5ca1e5dee0507a420f2005"
OWN={"llama-server.exe","llama-server-impl.dll","llama.dll","llama-common.dll",
     "ggml.dll","ggml-base.dll","ggml-cpu.dll","ggml-hip.dll","mtmd.dll"}
def smoke(archive,build_bin,destination):
    if OWN!=ENGINE-LINKED_EXES or PIN["id"]!=16535602272 or PIN["test_id"]!="Test18":
        raise ValueError("reference staging contract drift")
    if destination.exists():raise FileExistsError("new research runtime directory required")
    with tempfile.TemporaryDirectory() as d:
        inner=Path(d)/"parent.zip"
        open_parent(archive,inner,PIN)
        if entry(inner,"reference")["sha256"]!=INNER:
            raise ValueError("reference inner ZIP identity mismatch")
        with zipfile.ZipFile(inner) as z:
            _,manifest=validate_parent(z,PIN)
            selected={rel for rel in manifest["files"] if runtime_member(rel)}
            if {f"hip/{n}" for n in DLLS}-selected or not {
                ".kpack/blas_lib_gfx1151.kpack",".kpack/solver_lib_gfx1151.kpack",
                "hip/rocblas/library/gfx1151/TensileLibrary_lazy_gfx1151.dat"} <= selected:
                raise ValueError("incomplete reviewed runtime")
            if any("hip/"+n in selected for n in OWN):
                raise ValueError("reference engine must never enter runtime")
            own={name:file_record(build_bin/name) for name in sorted(OWN)}
            hip=destination/"hip";hip.mkdir(parents=True)
            for name in sorted(OWN):shutil.copyfile(build_bin/name,hip/name)
            for rel in sorted(selected):
                dest=destination/safe(rel)
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open("xb") as f:f.write(z.read(rel))
                verify(dest.read_bytes(),manifest["files"][rel])
            contract=json.loads(z.read("licenses/original-runtime-contract.json"))
    if {name:file_record(hip/name) for name in sorted(OWN)}!=own:
        raise ValueError("research engine copy drift")
    audit=check_pe(hip,set(contract["external_imports"]))
    env=smoke_environment(os.environ)
    env["ROCBLAS_TENSILE_LIBPATH"]=str(hip/"rocblas/library/gfx1151")
    observations={}
    for mode,tail,deps in (("off","0","0"),("tail_only","1","0"),("deps_only","0","1"),("tail_and_deps","1","1")):
        env["Q4R_EXPERIMENTAL_HC_LATE_TAIL"]=tail
        env["Q4R_EXPERIMENTAL_HC_LATE_TAIL_DEPS"]=deps
        env["Q4R_EXPERIMENTAL_HC_LATE_TAIL_CHECK"]="0"
        with tempfile.TemporaryDirectory() as cwd:
            result=subprocess.run([str((hip/"llama-server.exe").resolve()),"--version"],cwd=cwd,
                env=env,capture_output=True,timeout=60)
        output=result.stdout+result.stderr
        if result.returncode or b"version:" not in output.lower():
            raise RuntimeError("model-free server version smoke failed: "+str(result.returncode))
        observations[mode]=dict(exit=result.returncode,version_marker=True)
        print("Q4R_HC_LATE_TAIL_DT_RUNTIME_VERSION PASS mode="+mode+" physical_gpu=NOT_RUN",flush=True)
    return dict(reference_id=PIN["id"],reference_inner_sha256=INNER,own_binaries=own,
        pe_audit=audit,version_smoke=observations,device_dispatch="NOT_RUN",
        limitations=["Own linked engine only; exact reviewed CI-local dependencies.",
                     "--version does not load a model or execute the HC late-tail scheduler or epilogue.",
                     "No dynamic-load completeness, physical GPU parity or portable release claim."])
