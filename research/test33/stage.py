"""Stage the single-engine Test33 delta after Test32 source attestation."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve()
patch = here / "engine.patch"
base = json.loads(Path(sys.argv[2]).read_bytes()) if len(sys.argv)>2 else None
targets = [line[6:] for line in patch.read_text(encoding="utf-8").splitlines() if line.startswith("+++ b/")]
new = {"src/models/nemochonk.cpp": "nemochonk.cpp", "common/q4r33.h": "q4r33.h", "src/q4r33.h": "q4r33.h"}
def record(p):
    data = (src/p).read_bytes()
    return dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
if base:
    for name, info in base["files"].items():
        if info != record(name):
            raise ValueError("Test32 input drift "+name)
if any((src/p).exists() for p in new) or len(set(targets))!=19:
    raise ValueError("Test33 input/scope")
subprocess.run(["git","apply","--whitespace=error","-"],cwd=src,check=True,
               input=patch.read_bytes().replace(b"\r\n",b"\n"))
for path, source in new.items():
    shutil.copyfile(here/source,src/path)
if base:
    base["files"].update({p:record(p) for p in targets+list(new)})
    base["test33_delta"]=targets+list(new)
    base["nano_reference"]="ggml-org/llama.cpp@3ea58b123c87a5a9f414fd9cd7476092655e6b8f"
    Path("work/source33.json").write_text(json.dumps(base,sort_keys=True,indent=2)+"\n",encoding="utf-8")
print("Test33 staged",len(targets),len(new))
