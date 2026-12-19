"""Audit downloaded Test38 independently against the official digest and Test37.
Provide in order the Test38 and Test37 outer ZIPs, staged engine directory,
GitHub SHA-256 without a prefix and the exact binary build commit.
No extraction, execution of package contents or network access.
"""
from pathlib import Path, PurePosixPath
import hashlib, sys, json, zipfile, io
def sha(data):
    return hashlib.sha256(data).hexdigest()
if not __debug__ or len(sys.argv)!=6:
    raise SystemExit("Use Python without -O and pass outer38 outer37 staged38 sha256 commit")
outer,previous,root,digest,commit=sys.argv[1:]
raw=Path(outer).read_bytes()
assert sha(raw)==digest
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    assert z.namelist()==["Qwen4-Rulith_Portable_gfx1151_Test38-Studio.zip"],z.namelist()
    payload=z.read(z.namelist()[0])
del raw
print("inner",sha(payload),len(payload))
with zipfile.ZipFile(io.BytesIO(payload)) as z:
    data=json.loads(z.read("portable-manifest.json"))
    assert data["test_id"]=="Test38" and data["experimental"]
    assert data["package_commit"]==commit
    inv=data["files"]
    assert len(z.namelist())==597 and len(inv)==596
    assert set(inv)==set(z.namelist())-{"portable-manifest.json"}
    old=json.loads(z.read("licenses/test37-manifest.json"))["files"]
    assert len(old)==594 and set(old)<=set(inv)
    with zipfile.ZipFile(previous) as prior:
        oldinner=prior.read(prior.namelist()[0])
        assert sha(oldinner)==data['sources']['parent']=="add7e33c9ac15e13fbacdb47e56f9bc98871b757a01e59af7725bed9a74e2990"
        with zipfile.ZipFile(io.BytesIO(oldinner)) as base:
            assert z.read("licenses/test37-manifest.json")==base.read("portable-manifest.json")
        del oldinner
    for part in ('hip/', '.kpack/', 'ds41/'):
        assert any(p.startswith(part) for p in inv)
    print("checks",str(data["checks"])[:175])
    changes=set()
    for path,info in inv.items():
        name=PurePosixPath(path)
        assert not name.is_absolute() and ".." not in name.parts and "\\" not in path
        content=z.read(path)
        assert info["bytes"]==len(content) and info["sha256"]==sha(content),path
        if path not in old or old[path]["sha256"]!=info["sha256"]: changes.add(path)
    print("changes", sorted(changes))
    assert {"hip/llama-common.dll","hip/llama.dll","hip/llama-server-impl.dll","START_HIER.txt"}<=changes
    assert changes<=set(["licenses/test37-manifest.json","licenses/test38-source.json","hip/llama-common.dll","hip/llama.dll","hip/mtmd.dll","hip/llama-server-impl.dll","START_HIER.txt"])
    src=json.loads(z.read("licenses/test38-source.json"))
    prev=json.loads(z.read("licenses/test37-source.json"))
    assert set(src["files"]) == set(prev["files"]) | set(src["test38_delta"])
    assert {k for k,v in src["files"].items() if prev["files"].get(k)!=v}==set(src["test38_delta"])
    assert len(src["test38_delta"])==15
    for p in src["test38_delta"]:
        name=PurePosixPath(p)
        assert not name.is_absolute() and ".." not in name.parts and "\\" not in p and ":" not in p
        assert sha(Path(root,p).read_bytes())==src["files"][p]["sha256"],p
    assert b"TEST_ONLY_36" not in z.read("hip/llama-common.dll")
    assert b"Q4R_MUSE36 borrowed=" in z.read("hip/llama-common.dll")
    assert b"inkling2" in z.read("hip/llama.dll")
    assert b"Q4R_ROUND36" in z.read("hip/llama-server-impl.dll")
    assert b"Q4R_CHAT37" in z.read("hip/llama-server-impl.dll")
    assert b"Q4R_MUSE_PACK37 active=1" in z.read("hip/llama.dll")
    assert b"Q4R_MUSE_ANCHOR37" in z.read("hip/llama.dll")
    for lib,markers in [("llama",("Q4R_MUSE38_PREFIX","Q4R_PHASE38")),("llama-common",("Q4R_MAX38","Q4R_MUSE_PREFIX38")),("llama-server-impl",("Q4R_NANO38","Q4R_MUSE38_LIMIT","Q4R_LEX38"))]:
        pe=z.read("hip/"+lib+".dll")
        for marker in markers: assert marker.encode() in pe,marker
    assert b"Test38" in z.read("START_HIER.txt")
    print("payload",sum(info.file_size for info in z.infolist()),len(src["files"]))
    print("pe",[(k,v['x64_pe_files'],v['local_import_symbols_checked']) for k,v in data["checks"]["pe"].items()])
    print("Test38 independent archive verification PASS")
