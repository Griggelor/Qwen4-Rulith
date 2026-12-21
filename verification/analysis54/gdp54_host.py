"""Reproduce the GDP54 graph test against a staged engine on Linux with GCC."""
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 gdp54_host.py STAGED_ENGINE")
    engine = Path(sys.argv[1]).resolve()
    src = engine / "ggml/src"
    tests = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as work:
        def run(*cmd):
            subprocess.run(cmd, check=True, cwd=work)

        # The test never reads the build version or packages these objects.
        (Path(work) / "ggml-version.h").write_bytes((src / "ggml-version.h.in").read_bytes())
        options = ["-O1", "-ffunction-sections", "-fdata-sections", "-I.", "-I", src,
                   "-I", engine / "ggml/include"]
        objects = []
        for name in ("ggml.c", "ggml-quants.c", "ggml-exl3.c", "ggml.cpp",
                     "ggml-threading.cpp", "ggml-backend.cpp"):
            compiler = ["gcc", "-D_GNU_SOURCE"] if name.endswith(".c") else ["g++", "-std=c++17"]
            objects.append(name + ".o")
            run(*compiler, *options, "-c", src / name, "-o", objects[-1])
        run("g++", "-std=c++17", *options, "-fsanitize=undefined", "-fno-sanitize-recover=all",
            "-Wl,--gc-sections", tests / "gdp54.cpp", *objects, "-o", "probe")
        run("./probe")
        run("g++", "-std=c++17", *options, "-fsyntax-only", tests / "gdp54_device.cpp")
        run("g++", "-std=c++17", *options, "-fsyntax-only", "-I", engine / "src", "-I",
            engine / "include", "-I", engine / "vendor", engine / "src/models/nemochonk.cpp")


if __name__ == "__main__":
    main()
