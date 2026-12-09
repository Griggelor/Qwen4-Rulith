"""Import only the independently pinned, operator-qualified native PathFix launcher."""
import tempfile
import zipfile
from pathlib import Path
from test05_pathfix import PIN, LAUNCHER, EXE, open_parent, validate_parent, verify

def require_same_catalog(records, parent):
    paths={k for k in records if k=="hip/rocblas.dll" or k.startswith(("hip/rocblas/",".kpack/"))}
    source={k for k in parent if k=="hip/rocblas.dll" or k.startswith(("hip/rocblas/",".kpack/"))}
    must={"hip/rocblas.dll","hip/rocblas/library/gfx1151/TensileLibrary_lazy_gfx1151.dat",
          ".kpack/blas_lib_gfx1151.kpack"}
    if paths!=source or not must<=paths:
        raise ValueError("PathFix catalog/pack inventory mismatch")
    for rel in paths:
        if any(records[rel][k]!=parent[rel][k] for k in ("bytes","sha256")):
            raise ValueError("PathFix catalog/pack identity mismatch: "+rel)

def select_launcher(archive, records):
    with tempfile.TemporaryDirectory() as d:
        inner=Path(d)/"parent.zip"
        open_parent(archive,inner,PIN["launcher"])
        with zipfile.ZipFile(inner) as z:
            _,parent=validate_parent(z,PIN["launcher"])
            pathfix=parent.get("pathfix",{})
            if pathfix.get("schema")!=1 or pathfix.get("scope")!="process_local":
                raise ValueError("unexpected launcher provenance")
            require_same_catalog(records,parent["files"])
            binary=z.read(EXE)
            verify(binary,LAUNCHER)
    return binary, {"schema":1,"scope":"process_local","launcher_artifact":PIN["launcher"]["id"],
                    "launcher_archive_sha256":PIN["launcher"]["sha256"],
                    "launcher_sha256":LAUNCHER["sha256"],"engine_dlls_changed":False}
