"""Compile modified host translation units first, then run unchanged pinned HIP build.

CI developer tool only. Uses the pinned recipe's configure command, compiler,
environment and original full build; no alternative SDK, flags or artifact.
"""
import argparse
import importlib.util
from pathlib import Path
import subprocess

REQUIRED = (
    "common/CMakeFiles/llama-common.dir/speculative.cpp.obj",
    "tools/server/CMakeFiles/server-context.dir/server-context.cpp.obj",
)


def select_objects(listing):
    targets = [line.rsplit(": ", 1)[0].replace("\\", "/")
               for line in listing.splitlines() if ": " in line]
    result = []
    for expected in REQUIRED:
        matches = [t for t in targets if t == expected]
        if len(matches) != 1:
            raise RuntimeError(f"expected exactly one native Ninja object target: {expected}")
        result.append(matches[0])
    return result


def build(recipe):
    root = recipe.resolve()
    module_path = root / "bootstrap" / "bootstrap.py"
    spec = importlib.util.spec_from_file_location("q4r_pinned_bootstrap", module_path)
    if not spec or not spec.loader:
        raise RuntimeError("pinned bootstrap missing")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    original_run = module.run
    expected = ["cmake", "--build", module.BUILD, "--target",
                "llama-server", "llama-quantize", "llama-bench", "llama-perplexity"]
    called = False

    def checked_run(cmd, cwd=None, label="", env=None):
        nonlocal called
        if list(cmd) == expected:
            if called or not env:
                raise RuntimeError("unexpected duplicate build or absent pinned compiler environment")
            called = True
            ninja = root / "toolchain" / "ninja.exe"
            listing = subprocess.run([str(ninja), "-C", module.BUILD, "-t", "targets", "all"],
                                     check=True, env=env, capture_output=True,
                                     text=True, encoding="utf-8", errors="replace").stdout
            objects = select_objects(listing)
            print("Q4R_HOST_PREFLIGHT begin", flush=True)
            original_run([str(ninja), "-C", module.BUILD, "-j", "2", *objects],
                         label="native host object compile", env=env)
            print("Q4R_HOST_PREFLIGHT pass; starting isolated Q8 research compile", flush=True)
            research = Path(__file__).resolve().parents[1] / "research" / "q8"
            build_dir = root / "q8-research-build"
            rocm = Path(env["ROCM_PATH"])
            compiler = rocm / "lib" / "llvm" / "bin" / "clang++.exe"
            devlib = "--rocm-device-lib-path=" + (rocm / "lib" / "llvm" / "amdgcn" / "bitcode").as_posix()
            original_run(["cmake", "-S", str(research), "-B", str(build_dir), "-G", "Ninja",
                          "-DCMAKE_MAKE_PROGRAM=" + str(ninja),
                          "-DCMAKE_CXX_COMPILER=" + compiler.as_posix(),
                          "-DCMAKE_PREFIX_PATH=" + (rocm / "lib" / "cmake").as_posix(),
                          "-DCMAKE_CXX_FLAGS=" + devlib, "-DCMAKE_BUILD_TYPE=Release"],
                         label="Q8 research configure", env=env)
            original_run(["cmake", "--build", str(build_dir), "--target", "q4r-q8-lane-probe"],
                         label="Q8 research compile", env=env)
            print("Q4R_Q8_RESEARCH_COMPILE pass; starting unchanged full HIP build", flush=True)
        elif label == "ninja":
            raise RuntimeError("pinned full-build command drift")
        return original_run(cmd, cwd=cwd, label=label, env=env)

    module.run = checked_run
    try:
        module.build()
        if not called:
            raise RuntimeError("pinned build did not execute host compile gate")
    finally:
        module.run = original_run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipe", type=Path, required=True)
    a = parser.parse_args()
    build(a.recipe)


if __name__ == "__main__":
    main()
