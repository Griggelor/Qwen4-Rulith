"""Validate and hash the static IRON artifact pair; never load a dispatch DLL."""
import hashlib
import json
from pathlib import Path
import sys

def export(root):
    root=root.resolve(strict=True)
    design=root/"q4r_q8_exact.xclbin"
    inst=root/"instructions.bin"
    if not design.is_file() or not inst.is_file():
        raise ValueError("missing compiled static design pair")
    n=inst.stat().st_size
    if not 0<n<=16*1024*1024 or n%4:
        raise ValueError("invalid instruction size")
    if not 0<design.stat().st_size<=256*1024*1024:
        raise ValueError("invalid design size")
    with design.open("rb") as f:
        if f.read(8)!=b"xclbin2\x00":
            raise ValueError("invalid xclbin magic")
    report={"schema":1,"state":"COMPILED_RESEARCH_ONLY",
            "instruction_abi":"static_le_uint32","instruction_words":n//4,
            "sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (design,inst)}}
    with (root/"design-evidence.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2);f.write("\n")
if __name__=="__main__":
    export(Path(sys.argv[1]))
