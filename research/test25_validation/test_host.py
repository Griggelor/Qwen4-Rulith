"""Reproduce the CPU lane simulation without compiling any HIP APIs."""
import subprocess
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
src = (here.parent / "test25_flash" / "hip.inc").read_text()
start = src.index("struct q4r_angles24 {")
end = src.index("// Compare the entire F16 boundary", start)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "host_kernel.inc").write_text(src[start:end] + "\n")
    exe = root / "arithmetic"
    subprocess.run(["g++", "-std=c++17", "-O2", "-ffp-contract=off", "-I", tmp,
                    str(here / "arithmetic.cpp"), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
