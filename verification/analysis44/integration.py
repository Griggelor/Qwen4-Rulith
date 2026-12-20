"""Read-only overlap audit of 0.9.0, 0.10.0 and the Test43 Windows stage."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def inventory(base, upstream, local):
    lock = json.loads(Path(__file__).with_name("overlap.json").read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        files = [Path(tmp) / s for s in ("local", "base", "upstream")]
        for rel, (blob, vendor, stage) in lock.items():
            parent = (base / rel).read_bytes() if blob else b""
            if blob:
                git_id = hashlib.sha1(b"blob " + str(len(parent)).encode() + b"\0" + parent).hexdigest()
                if git_id != blob:
                    raise ValueError("base drift in " + rel)
            elif (base / rel).exists():
                raise ValueError("unexpected base file " + rel)
            new = (upstream / rel).read_bytes()
            ours = (local / rel).read_bytes()
            if hashlib.sha256(new).hexdigest() != vendor or hashlib.sha256(ours).hexdigest() != stage:
                raise ValueError("release or Test43 drift in " + rel)
            for path, data in zip(files, (ours, parent, new)):
                path.write_bytes(data.replace(b"\r\n", b"\n"))
            if not blob and files[0].read_bytes() != files[2].read_bytes():
                yield rel, "add/add", None
                continue
            proc = subprocess.run(["git", "merge-file", "-p", "--diff3", *files],
                                  capture_output=True, check=False)
            conflicts = sum(x.startswith(b"<<<<<<< ") for x in proc.stdout.splitlines())
            if not 0 <= proc.returncode < 128 or proc.returncode != min(127, conflicts):
                raise ValueError("merge-file error in " + rel)
            yield rel, "conflict" if conflicts else "clean", conflicts


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("Pass the upstream base, 0.10.0 engine, and exact staged Test43 engine directories.")
    rows = list(inventory(*map(Path, sys.argv[1:])))
    print(json.dumps({"files": len(rows), "text_clean": sum(r[1]=="clean" for r in rows),
                      "conflicts": {r[0]:r[2] for r in rows if r[1]=="conflict"},
                      "add_add": [r[0] for r in rows if r[1]=="add/add"]}, indent=2))
