"""Static aligned instruction sites in the two pinned Test74 W2 kernels."""
from contextlib import contextmanager
from pathlib import Path
import ctypes as c
import json
import sys
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "test73"))
import hip73_isa as isa


@contextmanager
def decoder():
    lib = c.CDLL("libLLVM-19.so")
    for component in ("TargetInfo", "Target", "TargetMC", "Disassembler"):
        getattr(lib, "LLVMInitializeAMDGPU" + component)()
    ptr, sz = c.c_void_p, c.c_size_t
    create = lib.LLVMCreateDisasmCPU
    create.argtypes = [c.c_char_p, c.c_char_p, ptr, c.c_int, ptr, ptr]
    create.restype = ptr
    ctx = create(b"amdgcn-amd-amdhsa", b"gfx1151", None, 0, None, None)
    isa.require(ctx, "cannot initialize decoder")
    decode = lib.LLVMDisasmInstruction
    decode.argtypes = [ptr, ptr, c.c_uint64, c.c_uint64, ptr, sz]
    decode.restype = sz
    lib.LLVMDisasmDispose.argtypes = [ptr]
    lib.LLVMDisasmDispose.restype = None
    try:
        def sites(code, start):
            raw, out = c.create_string_buffer(code), c.create_string_buffer(1024)
            for i in range(0, len(code), 4):
                n = decode(ctx, c.byref(raw, i), len(code)-i, start+i, out, len(out))
                if n == 8:
                    op = out.value.decode().strip()
                    if op.startswith(("global_load_d16_u8 ", "global_load_b64 ", "v_dot4_i32_iu8 ")):
                        yield i, op
        yield sites
    finally:
        lib.LLVMDisasmDispose(ctx)


def audit(path):
    meta = json.loads((root / "test74/hip74_isa.json").read_bytes())
    wanted = {v["sha256"]: k for k, v in meta["kernels"].items()
              if "q4r71_dual" in k and "Lb1E" in k}
    isa.require(len(wanted) == 2, "wrong selector")
    found = {}
    original = isa.llvm()
    with decoder() as sites:
        def inspect(code, address):
            digest = isa.sha(code)
            if digest in wanted:
                found[wanted[digest]] = list(sites(code, address))
            return original(code, address)
        # Reuse the production audit of the ZIP, DLL digest, ELF symbols and metadata.
        with patch.object(isa, "llvm", return_value=inspect):
            current = isa.analyze(path, root / "test74/hip.json")
    isa.require(current == meta and len(found) == 2, "different device code")
    for symbol, ins in sorted(found.items()):
        loads = [(i, s) for i, s in ins if s.startswith("global_load")]
        dots = [i for i, s in ins if s.startswith("v_dot4")]
        for op in ("global_load_d16_u8 ", "global_load_b64 "):
            isa.require(sum(s.startswith(op) for _, s in loads) == 4, "load count " + op)
        isa.require(dots and loads[-1][0] < min(dots), "revisit load pattern")
        print(symbol, "first aligned dot4", hex(min(dots)))
        for i, s in loads:
            print(hex(i), s)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python w2_sites.py Test74-Radeon-Complete.zip")
    audit(Path(sys.argv[1]))
