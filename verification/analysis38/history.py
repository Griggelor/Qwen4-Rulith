"""Run from a Test38 checkout. Only headers and a C++17 compiler are needed."""
from pathlib import Path
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
repo=here.parents[1]
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)
    for name in ("chat37.h","lex37.h"):
        (path/name).write_bytes((repo/"research/test37"/name).read_bytes().replace(b"\r\n",b"\n"))
    patch=(repo/"research/test38/engine.patch").read_bytes().replace(b"\r\n",b"\n")
    for new in (False,True):
        if new:
            subprocess.run(["git","apply","-p2","--include=chat37.h","--include=lex37.h","--whitespace=error","-"],
                    cwd=path,input=patch,check=True)
        print("Test38" if new else "Test37",flush=True)
        exe=path/("history38.exe" if new else "history37.exe")
        subprocess.run([sys.argv[1],"-std=c++17","-O2",*(["-DCURRENT38"] if new else []),
                        "-I",str(path),str(here/"history.cpp"),"-o",str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
