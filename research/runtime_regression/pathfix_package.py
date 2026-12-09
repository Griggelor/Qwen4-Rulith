"""Test native launcher and package exact Test02 derivative. GPU NOT_RUN."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from compare_runtime import entry, extract_test02

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "portable"))
from package_portable import check_pe, smoke_environment

def fixture(launcher, mock):
    with tempfile.TemporaryDirectory(prefix="q4r-launch-") as t:
        root = Path(t)
        hip = root / "portable with spaces" / "hip"
        hip.mkdir(parents=True)
        executable = hip / "llama-server.exe"
        shutil.copy2(launcher, executable)
        shutil.copy2(mock, hip / "llama-server-impl.dll")
        lib = hip / "rocblas" / "library"
        (lib / "gfx1151").mkdir(parents=True)
        db = lib / "gfx1151" / "TensileLibrary_lazy_gfx1151.dat"
        db.write_bytes(b"fixture")
        (hip / "rocblas.dll").write_bytes(b"fixture")
        (hip.parent / ".kpack").mkdir()
        (hip.parent / ".kpack" / "blas_lib_gfx1151.kpack").write_bytes(b"fixture")
        env = dict(os.environ)
        env["ROCBLAS_TENSILE_LIBPATH"] = str(root / "external-invalid")
        cmd = [str(executable), str(lib), "argument with spaces"]
        a = subprocess.run(cmd, env=env, cwd=root, capture_output=True, text=True, timeout=30)
        if a.returncode != 37 or "replaced=1" not in a.stderr or "argv_matches=1" not in a.stdout:
            raise RuntimeError("foreign catalog/argv fixture failed: " + repr((a.returncode,a.stdout,a.stderr)))
        env.pop("ROCBLAS_TENSILE_LIBPATH")
        b = subprocess.run(cmd, env=env, cwd=root, capture_output=True, text=True, timeout=30)
        if b.returncode != 37 or "replaced=0" not in b.stderr:
            raise RuntimeError("unset environment fixture failed")
        required = [(db, "rocblas/library/gfx1151/TensileLibrary_lazy_gfx1151.dat"),
                    (hip / "rocblas.dll", "rocblas.dll"),
                    (hip.parent / ".kpack" / "blas_lib_gfx1151.kpack", "../.kpack/blas_lib_gfx1151.kpack"),
                    (hip / "llama-server-impl.dll", "llama-server-impl.dll")]
        for path, label in required:
            original = path.read_bytes()
            path.unlink()
            c = subprocess.run(cmd, env=env, cwd=root, capture_output=True, text=True, timeout=30)
            if (c.returncode != 78 or "incomplete_local_bundle" not in c.stderr
                    or "missing="+label+" win32_error=" not in c.stderr or "Q4R_MOCK" in c.stdout):
                raise RuntimeError("missing component must be identified before engine load: "+label)
            path.mkdir()
            d = subprocess.run(cmd, env=env, cwd=root, capture_output=True, text=True, timeout=30)
            if d.returncode != 78 or "not_file="+label not in d.stderr or "Q4R_MOCK" in d.stdout:
                raise RuntimeError("directory must not qualify as required file: "+label)
            path.rmdir()
            path.write_bytes(original)
        # Reproduce copying only hip into a new backend folder.
        copied = root / "only hip"
        shutil.copytree(hip, copied)
        e = subprocess.run([str(copied/"llama-server.exe"),str(copied/"rocblas"/"library"),"argument with spaces"],
                           env=env, cwd=root, capture_output=True, text=True, timeout=30)
        if e.returncode != 78 or "missing=../.kpack/blas_lib_gfx1151.kpack" not in e.stderr:
            raise RuntimeError("hip-only copy regression")
        # No short-circuit: missing multiple files lists each.
        db.unlink()
        (hip / "rocblas.dll").unlink()
        f = subprocess.run(cmd, env=env, cwd=root, capture_output=True, text=True, timeout=30)
        if f.returncode != 78 or any("missing="+label+" win32_error=" not in f.stderr for _,label in required[:2]):
            raise RuntimeError("multiple missing component diagnostics")
    print("Native launcher fixtures PASS: environment, cwd, argv, exit status, all missing/directory cases, hip-only copy")

def package(launcher, test02, work, archive, report):
    root = extract_test02(test02, work)
    manifest_path = root / "portable-manifest.json"
    original_bytes = manifest_path.read_bytes()
    manifest = json.loads(original_bytes)
    parent = root / "licenses" / "test02-parent-manifest.json"
    parent.write_bytes(original_bytes)
    rel = "hip/llama-server.exe"
    original = manifest["files"][rel]
    shutil.copy2(launcher, root / rel)
    manifest["files"][rel] = {**entry(root / rel), "origin":"native app-local ROCm catalog launcher"}
    manifest["files"]["licenses/test02-parent-manifest.json"] = {
        **entry(parent), "origin":"exact parent Test02 manifest"}
    guide = root / "START_HIER.txt"
    guide.write_text(
        "Qwen4-Rulith Test02-PathFix2 - experimenteller Flash-Next-Diagnosetest\n\n"
        "ZIP komplett in einen neuen kurzen Ordner entpacken; hip in Unsloth Studio als Custom Backend waehlen. "
        ".kpack muss Geschwisterordner bleiben. Nicht nur hip kopieren! GitHub liefert ein aeusseres ZIP, "
        "darin das eigentliche portable ZIP: beide Ebenen vollstaendig entpacken.\n"
        "Erwartet: <Ordner>/hip/llama-server.exe und <Ordner>/.kpack/blas_lib_gfx1151.kpack. "
        "Bei incomplete_local_bundle nennt der Log jede fehlende Datei relativ zu hip und den Windows-Fehlercode.\n"
        "Kein SDK, keine Installation, keine Aenderung des bisherigen Backends.\n"
        "Einzige binaere Aenderung gegenueber Test02: der native llama-server.exe-Einstieg setzt vor DLL-Laden "
        "ROCBLAS_TENSILE_LIBPATH auf den mitgelieferten lokalen Katalog. "
        "Prozesslokal, keine Registry- oder Systemumgebungs-Aenderung. "
        "Log Q4R_ROCBLAS_PATH local=1; replaced=1 bedeutet externer/abweichender Wert ersetzt. "
        "Alle Engine-DLLs, ROCm-DLLs und OpenMP bleiben exakt Test02. "
        "Hardwaretest und Ursachenbestaetigung offen.\n", encoding="utf-8")
    manifest["files"]["START_HIER.txt"] = {**entry(guide),"origin":"path-fix diagnostic guide"}
    contract = json.loads((root / "licenses/original-runtime-contract.json").read_bytes())
    manifest["pe"] = check_pe(root / "hip", set(contract["external_imports"]))
    env = smoke_environment(os.environ)
    env["ROCBLAS_TENSILE_LIBPATH"] = str(work.resolve() / "intentionally-missing-external")
    with tempfile.TemporaryDirectory() as cwd:
        r = subprocess.run([str((root / rel).resolve()), "--version"], env=env, cwd=cwd,
                           capture_output=True, text=True, errors="replace", timeout=60)
    if r.returncode or "version:" not in r.stdout+r.stderr or "schema=2 local=1 replaced=1" not in r.stderr:
        raise RuntimeError("real server version smoke failed: " + repr((r.returncode,r.stdout,r.stderr)))
    manifest.update(state="PATHFIX_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED",test_id="Test02-PathFix2",
                    gpu_test="NOT_RUN", package_commit=os.environ.get("GITHUB_SHA"),
                    parent_launcher=original,
                    pathfix={"schema":2,"control":"ROCBLAS_TENSILE_LIBPATH","scope":"process_local",
                             "engine_dlls_changed":False,"openmp_changed":False,
                             "original_manifest_sha256":hashlib.sha256(original_bytes).hexdigest()},
                    version_smoke={"state":"PASS","hostile_catalog_override":True,
                                   "output":(r.stdout+r.stderr).strip()})
    manifest_path.write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    if actual != set(manifest["files"]) | {"portable-manifest.json"}:
        raise ValueError("unexpected derivative package inventory")
    for p,e in manifest["files"].items():
        if entry(root/p) != {k:e[k] for k in ("bytes","sha256")}:
            raise ValueError("derivative file mismatch")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for p in sorted(actual):
            z.write(root/p,p)
    with zipfile.ZipFile(archive) as z:
        if set(z.namelist()) != actual or z.testzip() is not None:
            raise ValueError("archive CRC/inventory mismatch")
        for p,e in manifest["files"].items():
            b=z.read(p)
            if len(b)!=e["bytes"] or hashlib.sha256(b).hexdigest()!=e["sha256"]:
                raise ValueError("archive file mismatch")
    report.write_text(json.dumps({"manifest":manifest,"archive":entry(archive)},indent=2),encoding="utf-8")
    print("PathFix package smoke PASS, GPU NOT_RUN:", entry(archive))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("launcher","mock","test02","work","archive","report"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    fixture(a.launcher.resolve(),a.mock.resolve())
    package(a.launcher.resolve(),a.test02,a.work,a.archive,a.report)

if __name__=="__main__":
    main()
