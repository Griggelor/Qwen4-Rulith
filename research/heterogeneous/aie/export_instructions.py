"""Build-time only: convert trusted fixed-design dispatch library to raw instructions.

Requires the exact zero-scalar dispatch ABI. A stale/unsupported library is
a compile-pipeline blocker, not a reason to guess its function signature.
"""
import ctypes
import hashlib
import json
from pathlib import Path
import struct
import sys

def export(root):
    root=root.resolve(strict=True)
    lib=root/"q4r_q8_exact_dispatch.so"
    design=root/"q4r_q8_exact.xclbin"
    if not design.is_file() or not lib.is_file():
        raise ValueError("missing compiled design")
    dispatch=ctypes.CDLL(str(lib))
    abi=dispatch.dispatch_abi
    abi.argtypes=[]
    abi.restype=ctypes.c_char_p
    if abi()!=b"":
        raise ValueError("expected exact zero-scalar dispatch ABI")
    fn=dispatch.dispatch_generate
    fn.argtypes=[ctypes.POINTER(ctypes.POINTER(ctypes.c_uint32))]
    fn.restype=ctypes.c_int64
    ptr=ctypes.POINTER(ctypes.c_uint32)()
    n=fn(ctypes.byref(ptr))
    if not 0<n<=4*1024*1024 or not ptr:
        raise ValueError("instruction count")
    data=struct.pack("<"+"I"*n,*ptr[:n])
    dest=root/"instructions.bin"
    with dest.open("xb") as f:f.write(data)
    report={"schema":1,"state":"COMPILED_RESEARCH_ONLY","instruction_words":n,
            "sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (lib,design,dest)}}
    with (root/"design-evidence.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2);f.write("\n")
if __name__=="__main__":
    export(Path(sys.argv[1]))
