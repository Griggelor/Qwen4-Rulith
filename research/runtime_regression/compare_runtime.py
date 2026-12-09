"""Compare exact shipped Rulith 0.9.0 and Test02 files; never execute installer or binaries."""
import argparse
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path, PurePosixPath

OWN = {"llama-server.exe", "llama-server-impl.dll", "llama-common.dll", "llama.dll",
       "mtmd.dll", "ggml.dll", "ggml-base.dll", "ggml-cpu.dll", "ggml-hip.dll"}
CRT = {"msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll", "libomp140.x86_64.dll"}
PIN = {
    "official": {"bytes": 136354049, "sha256": "722b767bd27ccd4fccadfc4c93ca99f388de83e69e7df49998850f9c85d000fd"},
    "test02": {"bytes": 148057040, "sha256": "d19540d7769042703063451ac53d0b1d48066f8b1566fbfbc743ab8dc6583a9b"},
}
ARTIFACT = 16182581707

def entry(path):
    with path.open("rb") as f:
        return {"bytes": path.stat().st_size, "sha256": hashlib.file_digest(f, "sha256").hexdigest()}

def verify_pin(path, name):
    if entry(path) != PIN[name]:
        raise ValueError("archive identity mismatch: " + name)

def safe(name):
    p = PurePosixPath(name)
    if p.as_posix() != name or not p.parts or p.is_absolute() or any(
            x in (".", "..") or not re.fullmatch(r"[A-Za-z0-9_.+-]+", x) or x.endswith(".")
            or x.split(".", 1)[0].upper() in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))} for x in p.parts):
        raise ValueError("unsafe archive entry")
    return p

def extract_test02(outer, target):
    verify_pin(outer, "test02")
    target.mkdir()
    with zipfile.ZipFile(outer) as z:
        if len(z.infolist()) != 1 or z.infolist()[0].filename != "Qwen4-Rulith_Portable_gfx1151_Test02.zip":
            raise ValueError("unexpected outer inventory")
        inner = target / "inner.zip"
        with z.open(z.infolist()[0]) as src, inner.open("xb") as dst:
            import shutil
            shutil.copyfileobj(src, dst)
    root = target / "portable"
    root.mkdir()
    with zipfile.ZipFile(inner) as z:
        seen = set()
        for e in z.infolist():
            name = e.filename.rstrip("/") if e.is_dir() else e.filename
            p = safe(name)
            if e.is_dir():
                continue
            if name.lower() in seen or stat.S_ISLNK(e.external_attr >> 16):
                raise ValueError("duplicate or symbolic link")
            seen.add(name.lower())
            dst = root / p
            dst.parent.mkdir(parents=True, exist_ok=True)
            with dst.open("xb") as f:
                f.write(z.read(e))
    manifest = json.loads((root / "portable-manifest.json").read_bytes())
    if manifest.get("test_id", "Test02") != "Test02" or manifest["state"] != "PORTABLE_DIAGNOSTIC_WINDOWS_SMOKE_PASS":
        raise ValueError("unexpected Test02 manifest")
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    if actual != set(manifest["files"]) | {"portable-manifest.json"}:
        raise ValueError("Test02 manifest inventory drift")
    for rel, expected in manifest["files"].items():
        if entry(root / safe(rel)) != {k: expected[k] for k in ("bytes", "sha256")}:
            raise ValueError("Test02 manifest content drift")
    return root

def catalog(root):
    result = {}
    for folder in ("hip", ".kpack"):
        if not (root / folder).is_dir():
            raise ValueError("runtime folder missing: " + folder)
        for p in sorted((root / folder).rglob("*")):
            if p.is_file():
                if p.is_symlink():
                    raise ValueError("unexpected symbolic link")
                rel = p.relative_to(root).as_posix()
                safe(rel)
                key = rel.lower()
                if key in result:
                    raise ValueError("ambiguous case-insensitive path")
                result[key] = {"path": rel, **entry(p)}
    if not {f"hip/{n}" for n in OWN | CRT | {"rocblas.dll", "hipblas.dll", "amdhip64_7.dll"}} <= set(result):
        raise ValueError("incomplete engine or runtime")
    return result

def official_runtime(extracted):
    candidates = [p.parent for p in extracted.rglob("rocblas.dll")
                  if p.parent.name.lower() == "hip" and (p.parent / "llama-server.exe").is_file()]
    if len(candidates) != 1:
        raise ValueError("expected exactly one official hip runtime")
    binroot = candidates[0].parent
    bundle_path = binroot.parent / "BUNDLE.json"
    if not bundle_path.is_file():
        raise ValueError("official BUNDLE.json absent")
    bundle = json.loads(bundle_path.read_bytes())
    if bundle.get("gfx") != "gfx1151":
        raise ValueError("wrong official GPU target")
    actual = catalog(binroot)
    declared = {k[4:].lower(): v for k,v in bundle["files"].items()
                if k.startswith(("bin/hip/", "bin/.kpack/"))}
    if set(declared) != set(actual):
        raise ValueError("official runtime/BUNDLE inventory drift")
    for key, row in actual.items():
        if row["bytes"] != declared[key]["bytes"]:
            raise ValueError("official BUNDLE size drift")
    return actual, {"gfx": bundle["gfx"], "rocm": bundle.get("rocm"),
                    "upstream": bundle.get("upstream"),
                    "crt_origins": {k: declared["hip/"+k].get("from") for k in sorted(CRT)}}

def category(key):
    if key.startswith("hip/rocblas/") or key == "hip/rocblas.dll":
        return "rocblas"
    if key.startswith("hip/hipblaslt/") or key in ("hip/libhipblaslt.dll", "hip/libtensilelite-host.dll", "hip/origami.dll"):
        return "hipblaslt"
    if key.startswith(".kpack/") or key == "hip/rocm_kpack.dll":
        return "kpack"
    if key.removeprefix("hip/") in OWN:
        return "engine"
    if key.removeprefix("hip/") in CRT:
        return "crt_openmp"
    return "other_runtime"

def compare(official, ours):
    rows = []
    summary = {}
    for key in sorted(official.keys() | ours.keys()):
        a, b = official.get(key), ours.get(key)
        group = category(key)
        state = "ONLY_TEST02" if a is None else "ONLY_OFFICIAL" if b is None else "IDENTICAL" if (
            a["bytes"], a["sha256"]) == (b["bytes"], b["sha256"]) else "DIFFERENT"
        counts = summary.setdefault(group, {})
        counts[state] = counts.get(state, 0) + 1
        rows.append({"relative_path": key, "group": group, "state": state, "official": a, "test02": b})
    return {"groups": summary, "files": rows,
            "rocblas_and_catalog_identical": all(row["state"] == "IDENTICAL" for row in rows if row["group"] == "rocblas"),
            "runtime_identical": all(row["state"] == "IDENTICAL" for row in rows if row["group"] != "engine")}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("official-installer","official-extracted","test02-zip","work","out"):
        p.add_argument("--"+name, type=Path, required=True)
    a = p.parse_args()
    verify_pin(a.official_installer, "official")
    official, bundle = official_runtime(a.official_extracted)
    ours = catalog(extract_test02(a.test02_zip, a.work))
    result = {"schema": 1, "state": "STATIC_COMPARISON_ONLY", "gpu_test": "NOT_RUN",
              "archive_pins": PIN, "test02_artifact": ARTIFACT, "official_bundle": bundle,
              **compare(official, ours),
              "limitations": ["Archive comparison does not prove which files the user's live process loaded.",
                              "No execution, GPU, ABI or image correctness validation.",
                              "No official binaries redistributed. Differences are not automatically defects."]}
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps({k:result[k] for k in ("official_bundle","groups","rocblas_and_catalog_identical","runtime_identical")},indent=2))

if __name__ == "__main__":
    main()
