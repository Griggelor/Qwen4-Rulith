"""Reproduce the CPU lane simulation without compiling any HIP APIs."""
import subprocess
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
src = (here.parent / "test23_pool" / "hip.inc").read_text()
start = src.index("static __global__ void q4r_pool23_kernel(")
end = src.index("\n}", start) + 2
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "host_kernel.inc").write_text(src[start:end] + "\n")
    exe = root / "arithmetic"
    subprocess.run(["g++", "-std=c++17", "-O2", "-ffp-contract=off", "-I", tmp,
                    str(here / "arithmetic.cpp"), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
