"""Create Test05-PathFix from two exact, already audited portable packages.

No compiler, SDK download or changes to native engine DLLs. Only launcher is
taken from Test02-PathFix; never import its engine or runtime files.
"""
import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path
from package_portable import safe, check_pe, smoke_environment, entry

PIN = {
    "base": {"id": 16273532829, "run": 48285951979, "bytes": 148206153,
             "sha256": "76f94ee49d4f2e398fe95581a69c623abcf9ba16eb31de0e3c4d937575a2909e",
             "inner": "Qwen4-Rulith_Portable_gfx1151_Test05.zip", "test_id": "Test05",
             "state": "PORTABLE_DIAGNOSTIC_WINDOWS_SMOKE_PASS"},
    "launcher": {"id": 16293656468, "run": 48318586610, "bytes": 148083597,
                 "sha256": "123dade82b51b0bc4b36eed17fd8f8b3aed6402deb1a11cb0c9d857eb3d79a8f",
                 "inner": "Qwen4-Rulith_Portable_gfx1151_Test02-PathFix.zip", "test_id": "Test02-PathFix",
                 "state": "PATHFIX_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED"},
}
EXE = "hip/llama-server.exe"
LAUNCHER = {"sha256": "2737cfa6ee312d79cb609758571bd9857989e79c7700baedba407bdb7048ea4e", "bytes": 28160}
BASE_EXE = {"sha256": "23e60b2ce59dba68aca38d925ee37d499d731ac556a1c5e2cee63ea74852a7c7", "bytes": 9728}
ENGINE_COMMIT = "f128eb474a12085cb809f30f42023eba1eb5ac69"

def identity(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

def verify(data, expected):
    if identity(data) != {k: expected[k] for k in ("bytes", "sha256")}:
        raise ValueError("pinned file identity mismatch")

def open_parent(archive, inner, pin):
    actual = entry(archive, "source")
    if any(actual[k] != pin[k] for k in ("sha256","bytes")):
        raise ValueError("parent Actions artifact identity mismatch")
    with zipfile.ZipFile(archive) as z:
        if z.namelist() != [pin["inner"]]:
            raise ValueError("unexpected parent archive inventory")
        with z.open(pin["inner"]) as src, inner.open("xb") as dst:
            shutil.copyfileobj(src, dst)

def validate_parent(z, pin):
    names = z.namelist()
    if len(names) != len(set(n.lower() for n in names)):
        raise ValueError("duplicate or case-colliding archive entries")
    for e in z.infolist():
        safe(e.filename)
        if e.is_dir() or stat.S_ISLNK(e.external_attr >> 16):
            raise ValueError("unexpected directory/symlink entry")
    raw = z.read("portable-manifest.json")
    m = json.loads(raw)
    if m.get("test_id") != pin["test_id"] or m.get("state") != pin["state"]:
        raise ValueError("parent manifest identity mismatch")
    if set(names) != set(m["files"]) | {"portable-manifest.json"}:
        raise ValueError("parent manifest inventory mismatch")
    for rel, expected in m["files"].items():
        verify(z.read(rel), expected)
    return raw, m

def replace_launcher(root, base, launcher_bytes, launcher_manifest, parent_raw):
    if base.get("engine_commit") != ENGINE_COMMIT or base.get("engine_artifact") != 16269786233:
        raise ValueError("unexpected Test05 engine provenance")
    verify((root / EXE).read_bytes(), BASE_EXE)
    verify(launcher_bytes, LAUNCHER)
    if launcher_manifest.get("pathfix",{}).get("schema") != 1 or launcher_manifest.get("pathfix",{}).get("scope") != "process_local":
        raise ValueError("wrong launcher variant")
    # Require exact runtime layout; source and destination package must agree
    # on every catalog/pack file the launcher relies on.
    runtime = [k for k in base["files"] if k.startswith(("hip/rocblas/",".kpack/")) or k == "hip/rocblas.dll"]
    if not runtime or "hip/rocblas.dll" not in runtime or ".kpack/blas_lib_gfx1151.kpack" not in runtime:
        raise ValueError("missing required local catalog or pack")
    for rel in runtime:
        source = launcher_manifest["files"].get(rel)
        if not source or any(source[k]!=base["files"][rel][k] for k in ("bytes","sha256")):
            raise ValueError("launcher parent catalog identity mismatch")
    new = json.loads(json.dumps(base))
    (root / EXE).write_bytes(launcher_bytes)
    new["files"][EXE] = entry(root/EXE, "exact Test02-PathFix native launcher")
    parent = "licenses/test05-parent-manifest.json"
    (root/parent).write_bytes(parent_raw)
    new["files"][parent] = entry(root/parent,"exact parent Test05 manifest")
    guide = root/"START_HIER.txt"
    with guide.open("a", encoding="utf-8") as f:
        f.write("\nTest05-PathFix: exakt der Test02-PathFix Launcher, keine Engine-DLL-Aenderung. "
                "ROCBLAS_TENSILE_LIBPATH wird vor dem DLL-Laden nur fuer diesen Prozess "
                "auf den lokalen Katalog gesetzt. Vollstaendig entpacken (beide ZIP-Ebenen). "
                "Nicht nur hip kopieren: .kpack muss neben hip liegen. "
                "Log Q4R_ROCBLAS_PATH local=1 replaced=0/1. "
                "Test05 GPU/Flash-Next Regression noch nicht validiert.\n")
    new["files"]["START_HIER.txt"] = entry(guide,"Test05 plus PathFix operator guide")
    new.update(test_id="Test05-PathFix",state="PATHFIX_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED",
               gpu_test="NOT_RUN",package_commit=os.environ.get("GITHUB_SHA"),
               pathfix={"schema":1,"scope":"process_local","launcher_artifact":PIN["launcher"]["id"],
                        "base_artifact":PIN["base"]["id"],"launcher_sha256":LAUNCHER["sha256"],
                        "base_manifest_sha256":identity(parent_raw)["sha256"],"engine_dlls_changed":False})
    # Explicitly constrain the derivative to launcher and nonbinary metadata.
    changed = {k for k,v in base["files"].items() if any(new["files"][k][f]!=v[f] for f in ("bytes","sha256"))}
    if changed != {EXE,"START_HIER.txt"} or set(new["files"])-set(base["files"])!={parent}:
        raise ValueError("unexpected derivative modifications")
    return new

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("base","launcher","work","archive","report"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    a.work.mkdir()
    basezip=a.work/"base.zip"
    launcherzip=a.work/"launcher.zip"
    open_parent(a.base,basezip,PIN["base"])
    open_parent(a.launcher,launcherzip,PIN["launcher"])
    root=a.work/"portable"
    root.mkdir()
    with zipfile.ZipFile(basezip) as z:
        raw,base=validate_parent(z,PIN["base"])
        for rel in base["files"]:
            dest=root/safe(rel)
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(z.read(rel))
    with zipfile.ZipFile(launcherzip) as z:
        _,parent=validate_parent(z,PIN["launcher"])
        new=replace_launcher(root,base,z.read(EXE),parent,raw)
    contract=json.loads((root/"licenses/original-runtime-contract.json").read_bytes())
    new["pe"]=check_pe(root/"hip",set(contract["external_imports"]))
    env=smoke_environment(os.environ)
    env["ROCBLAS_TENSILE_LIBPATH"]=str(a.work.resolve()/"deliberately-invalid-external")
    with tempfile.TemporaryDirectory() as cwd:
        r=subprocess.run([str((root/EXE).resolve()),"--version"],env=env,cwd=cwd,
                         capture_output=True,text=True,errors="replace",timeout=60)
    if r.returncode or "version:" not in r.stdout+r.stderr or "local=1 replaced=1" not in r.stderr:
        raise RuntimeError("real Test05 version smoke with conflicting catalog failed: "+repr((r.returncode,r.stdout,r.stderr)))
    new["version_smoke"]={"state":"PASS","hostile_catalog_override":True,"output":(r.stdout+r.stderr).strip()}
    (root/"portable-manifest.json").write_text(json.dumps(new,indent=2),encoding="utf-8")
    names={f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file()}
    if names!=set(new["files"])|{"portable-manifest.json"}:
        raise ValueError("derived inventory mismatch")
    with zipfile.ZipFile(a.archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel in sorted(names):
            z.write(root/rel,rel)
    with zipfile.ZipFile(a.archive) as z:
        if set(z.namelist())!=names or z.testzip() is not None:
            raise ValueError("derived ZIP inventory/CRC mismatch")
        for rel,e in new["files"].items():
            verify(z.read(rel),e)
    a.report.write_text(json.dumps({"manifest":new,"archive":entry(a.archive,"portable diagnostic")},indent=2),encoding="utf-8")
    print("Test05-PathFix: exact single-binary derivative and real version smoke PASS; GPU NOT_RUN")

if __name__=="__main__":
    main()
