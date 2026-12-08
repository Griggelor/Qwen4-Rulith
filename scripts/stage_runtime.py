"""Stage the backend only on a build runner; publish inventory, not runtime binaries."""
import argparse
import hashlib
import json
import os
import re
import runpy
import shutil
import subprocess
from pathlib import Path
from runtime_sources import OPENMP, resolve_openmp, staging_state

OWN = ("llama-server.exe", "llama-server-impl.dll", "llama-common.dll", "llama.dll",
       "mtmd.dll", "ggml.dll", "ggml-base.dll", "ggml-cpu.dll", "ggml-hip.dll")
VC = ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll")
GFX = "gfx1151"


def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def manifest_entry(path, origin):
    return {"bytes": path.stat().st_size, "sha256": sha256(path), "origin": origin}


def discover_closure(roots, search, imports):
    """Keep unknown imported names for explicit inspection, never silently drop them."""
    found, unknown, todo = {}, set(), list(roots)
    while todo:
        name = todo.pop().lower()
        if name in found or name in unknown:
            continue
        if name not in search:
            unknown.add(name)
            continue
        found[name] = search[name]
        todo.extend(imports(search[name]))
    return found, sorted(unknown)


def named_kpacks(data):
    return {m.group(1).decode() for m in re.finditer(
        rb'\.\./\.kpack/([A-Za-z0-9_]+)_@GFXARCH@\.kpack', data)}


def stage(root, out, report, lock):
    root, out, report = root.resolve(), out.resolve(), report.resolve()
    if out.exists() or report.exists():
        raise FileExistsError("stage and report paths must be new")
    if out == report or out in report.parents or report in out.parents:
        raise ValueError("stage and report must be separate trees")
    helper = runpy.run_path(str(root / "tools" / "make_runtime_bundle.py"))
    imports, vs_redist = helper["pe_imports"], helper["vs_redist"]
    runtime = root / "bin" / "hip"
    sdk_site = root / "toolchain" / "rocm-venv" / "Lib" / "site-packages"
    rocm = sdk_site / "_rocm_sdk_devel" / "bin"
    tree = root / "src" / "llama.cpp"
    out.mkdir(parents=True)
    report.mkdir(parents=True)
    entries, problems = {}, []

    def take(src, relative, origin):
        if not src or not src.is_file():
            problems.append("missing: " + relative)
            return
        dest = out / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            if sha256(src) != sha256(dest):
                raise ValueError("conflicting destination: " + relative)
            return
        shutil.copy2(src, dest)
        entries[relative] = manifest_entry(dest, origin)

    own = {n.lower(): runtime / n for n in OWN if (runtime / n).is_file()}
    for n in OWN:
        take(runtime / n, "bin/hip/" + n, "engine")
    sdk_dlls = {p.name.lower(): p for p in rocm.glob("*.dll")}
    vc = {n: vs_redist(n, "Microsoft.VC143.CRT") for n in VC}
    openmp, openmp_origin, audit_only = resolve_openmp(vs_redist)
    vc[OPENMP] = openmp
    for n, p in vc.items():
        take(p, "bin/hip/" + n, openmp_origin if n == OPENMP else "VS redistributable")
    search = {**sdk_dlls, **own, **{n: p for n, p in vc.items() if p}}
    found, unknown = discover_closure(OWN + tuple(vc), search, imports)
    for n, p in sorted(found.items()):
        if n in sdk_dlls and n not in own and n not in vc:
            take(p, "bin/hip/" + p.name, "ROCm SDK")
    # Windows system imports are not copied; classify runner availability only.
    system = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    external = {n: ("windows_api_set" if n.startswith(("api-ms-win-", "ext-ms-win-"))
                    else "runner_system32_present" if (system / n).is_file()
                    else "unresolved") for n in unknown}
    problems.extend("unresolved import: " + n for n, v in external.items() if v == "unresolved")

    for lib in ("rocblas", "hipblaslt"):
        src = rocm / lib / "library"
        if not src.is_dir():
            problems.append("missing library directory: " + lib)
            continue
        for p in sorted(src.rglob("*")):
            if not p.is_file():
                continue
            relative = p.relative_to(src)
            if any("gfx" in part.lower() and GFX not in part.lower() for part in relative.parts):
                continue
            take(p, f"bin/hip/{lib}/library/{relative.as_posix()}", "ROCm SDK kernel library")

    stems = set()
    for p in (out / "bin" / "hip").glob("*.dll"):
        stems |= named_kpacks(p.read_bytes())
    if "blas_lib" not in stems:
        problems.append("rocBLAS kpack reference not detected")
    # Include every named pack, including solver; no unproven omission.
    for stem in sorted(stems):
        name = f"{stem}_{GFX}.kpack"
        take(rocm.parent / ".kpack" / name, "bin/.kpack/" + name, "ROCm SDK kernel pack")

    licenses = {
        "NOTICE-Rulith.md": root / "NOTICE.md",
        "LICENSE-Rulith": root / "LICENSE",
        "LICENSE-llama.cpp": tree / "LICENSE",
        "LICENSE-hipfire-APACHE": tree / "licenses" / "LICENSE-hipfire-APACHE",
        "NOTICE-hipfire": tree / "licenses" / "NOTICE-hipfire",
        "LICENSE-exllamav3": tree / "ggml/src/ggml-cuda/vendors/kyojin/LICENSE",
        "LICENSE-crucible-APACHE": tree / "ggml/src/ggml-cuda/vendors/crucible/LICENSE",
        "NOTICE-crucible": tree / "ggml/src/ggml-cuda/vendors/crucible/NOTICE",
    }
    for n, p in licenses.items():
        take(p, "licenses/" + n, "upstream notice")
    # Inventory SDK license candidates, without asserting which license covers a binary.
    sdk_notices = {}
    for d in sorted(sdk_site.glob("*rocm*.dist-info")):
        for p in sorted(d.rglob("*")):
            if p.is_file() and (p.name.upper().startswith(("LICENSE", "NOTICE", "COPYING"))
                                or "licenses" in p.relative_to(d).parts):
                sdk_notices[p.relative_to(sdk_site).as_posix()] = manifest_entry(p, "SDK wheel")
    for d in (rocm.parent / "share" / "doc", rocm.parent / "share" / "licenses"):
        if d.is_dir():
            for p in sorted(d.rglob("*")):
                if p.is_file() and p.name.upper().startswith(("LICENSE", "NOTICE", "COPYING")):
                    sdk_notices[p.relative_to(sdk_site).as_posix()] = manifest_entry(p, "SDK component")
    py = root / "toolchain/rocm-venv/Scripts/python.exe"
    packages = json.loads(subprocess.check_output([str(py), "-m", "pip", "list", "--format=json"], text=True))
    cache = tree / "build" / "CMakeCache.txt"
    flags = [l for l in cache.read_text(encoding="utf-8").splitlines()
             if l.startswith(("GGML_", "LLAMA_", "AMDGPU_TARGETS:", "GPU_TARGETS:", "CMAKE_BUILD_TYPE:"))
             and not l.startswith(("GGML_SOURCE_DIR:", "LLAMA_SOURCE_DIR:"))] if cache.is_file() else []
    inventory = {"schema": 1, "state": staging_state(problems, audit_only),
                 "redistribution": "BLOCKED_NONREDIST_OPENMP" if audit_only else "PENDING",
                 "nonredistributable_files": ["bin/hip/" + OPENMP] if audit_only else [],
                 "gpu_test": "NOT_RUN",
                 "source_lock": lock, "project_commit": os.environ.get("GITHUB_SHA"),
                 "files": entries, "external_imports": external, "kpack_stems": sorted(stems),
                 "sdk_license_candidates": sdk_notices, "sdk_packages": packages,
                 "cmake_settings": flags, "problems": problems,
                 "limitations": ["normal PE imports only; delayed and dynamic loads require further tests",
                                 "runner System32 availability is not clean-target availability",
                                 "no SDK/VC license clearance implied",
                                 "no GPU execution or Unsloth test"]}
    (report / "runtime-inventory.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    (report / "SHA256SUMS.txt").write_text("".join(
        f"{v['sha256']}  {k}\n" for k, v in sorted(entries.items())), encoding="utf-8")
    # Test the package shape locally only. No binary upload in this workflow.
    if problems:
        raise RuntimeError("; ".join(problems))
    if audit_only:
        print("local staging audit complete; debug_nonredist OpenMP present; ZIP creation blocked")
        return
    archive = Path(shutil.make_archive(str(out), "zip", root_dir=out))
    (report / "archive-info.json").write_text(json.dumps(
        manifest_entry(archive, "local staging only"), indent=2), encoding="utf-8")
    print(f"staged {len(entries)} files; local ZIP generated; redistribution pending")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--stage", required=True, type=Path)
    p.add_argument("--report", required=True, type=Path)
    p.add_argument("--lock", required=True, type=Path)
    a = p.parse_args()
    stage(a.root, a.stage, a.report, json.loads(a.lock.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
