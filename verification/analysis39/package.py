"""Audit downloaded Test39 independently against the official digest and Test38.
Provide in order the Test39 and Test38 outer ZIPs, staged engine directory,
GitHub SHA-256 without a prefix and the exact binary build commit.
No extraction, execution of package contents or network access.
"""
from pathlib import Path, PurePosixPath
import hashlib, sys, json, zipfile, io
def sha(data):
    return hashlib.sha256(data).hexdigest()
if not __debug__ or len(sys.argv)!=6:
    raise SystemExit("Use Python without -O and pass outer39 outer38 staged39 sha256 commit")
outer,previous,root,digest,commit=sys.argv[1:]
raw=Path(outer).read_bytes()
assert sha(raw)==digest
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    assert z.namelist()==["Qwen4-Rulith_Portable_gfx1151_Test39-Studio.zip"],z.namelist()
    payload=z.read(z.namelist()[0])
del raw
print("inner",sha(payload),len(payload))
with zipfile.ZipFile(io.BytesIO(payload)) as z:
    data=json.loads(z.read("portable-manifest.json"))
    assert data["test_id"]=="Test39" and data["experimental"]
    assert data["package_commit"]==commit
    inv=data["files"]
    assert len(z.namelist())==599 and len(inv)==598
    assert set(inv)==set(z.namelist())-{"portable-manifest.json"}
    old=json.loads(z.read("licenses/test38-manifest.json"))["files"]
    assert len(old)==596 and set(old)<=set(inv)
    with zipfile.ZipFile(previous) as prior:
        oldinner=prior.read(prior.namelist()[0])
        assert sha(oldinner)==data['sources']['parent']=="6fa4af48b68a212d875ab373ed2801cf9ff5688aec7e7dbed81ee54062e03a75"
        with zipfile.ZipFile(io.BytesIO(oldinner)) as base:
            assert z.read("licenses/test38-manifest.json")==base.read("portable-manifest.json")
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
    assert changes<=set(["licenses/test38-manifest.json","licenses/test39-source.json","hip/llama-common.dll","hip/llama.dll","hip/mtmd.dll","hip/llama-server-impl.dll","START_HIER.txt"])
    src=json.loads(z.read("licenses/test39-source.json"))
    prev=json.loads(z.read("licenses/test38-source.json"))
    assert set(src["files"]) == set(prev["files"]) | set(src["test39_delta"])
    assert {k for k,v in src["files"].items() if prev["files"].get(k)!=v}==set(src["test39_delta"])
    assert len(src["test39_delta"])==11
    for p in src["test39_delta"]:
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
    for lib,markers in [("llama",("Q4R_MUSE38_PREFIX","Q4R_PHASE38","Q4R_GRAPH_REUSE39","Q4R_MUSE_STORE39")),("llama-common",("Q4R_MAX38","Q4R_MUSE_PREFIX38")),("llama-server-impl",("Q4R_NANO38","Q4R_MUSE38_LIMIT","Q4R_LEX38","Q4R_MUSE_CHAT39","Q4R_MUSE39_LIMIT","Q4R_MUSE39_LEARN","Q4R_NANO39","Q4R_PREFILL39"))]:
        pe=z.read("hip/"+lib+".dll")
        for marker in markers: assert marker.encode() in pe,marker
    assert b"Test39" in z.read("START_HIER.txt")
    hip=z.read("hip/ggml-hip.dll")
    for marker in (b"STRIX_GPU_TIMELINE",b"LLAMA_MMB"): assert marker in hip
    print("payload",sum(info.file_size for info in z.infolist()),len(src["files"]))
    print("pe",[(k,v['x64_pe_files'],v['local_import_symbols_checked']) for k,v in data["checks"]["pe"].items()])
    print("Test39 independent archive verification PASS")
