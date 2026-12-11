"""Verify extracted portable runtime files against their declared manifest.

Content identity only, not signature or trusted provenance. No file paths,
raw manifest fields, or file contents in returned report.
"""
import hashlib,json,re,stat
from pathlib import PurePosixPath

HEX=re.compile(r"[0-9a-f]{64}")
# Known diagnostic identities; accepting a name does not authenticate provenance.
TEST=re.compile(r"Test(?:0[1-9]|1[0-7])")
ROOTS=("hip",".kpack")
REQUIRED=("hip/llama-server.exe","hip/llama-server-impl.dll","hip/ggml-hip.dll",
          ".kpack/blas_lib_gfx1151.kpack")
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def safe_rel(rel):
    if not isinstance(rel,str) or not rel or "\\" in rel or ":" in rel or "\x00" in rel:
        raise ValueError("invalid portable manifest path")
    p=PurePosixPath(rel)
    if not p.parts or p.is_absolute() or p.as_posix()!=rel or any(x in (".","..") for x in p.parts):
        raise ValueError("invalid portable manifest path")
    return p

def link(p):
    try:
        info=p.lstat()
    except FileNotFoundError:
        return False
    # Covers junctions/reparse points even on Python versions without
    # Path.is_junction(). Check before resolve() discards the alias.
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info,"st_file_attributes",0)&stat.FILE_ATTRIBUTE_REPARSE_POINT)

def resolve_server(path):
    """Check selected executable and its immediate folder before resolving aliases."""
    if link(path) or link(path.parent):
        raise ValueError("linked server or runtime directory")
    path=path.resolve(strict=True)
    if path.name.lower()!="llama-server.exe" or not path.is_file():
        raise ValueError("explicit local llama-server.exe required")
    return path

def verify_runtime(hip,*,required=False):
    if link(hip):raise ValueError("linked runtime directory")
    hip=hip.resolve(strict=True);root=hip.parent
    manifest=root/"portable-manifest.json"
    if link(manifest):raise ValueError("linked portable manifest")
    if not manifest.exists():
        if required:raise ValueError("complete extracted portable manifest required")
        return None
    if hip.name!="hip" or not manifest.is_file() or manifest.stat().st_size>4*1024**2:
        raise ValueError("invalid portable manifest location or size")
    raw=manifest.read_bytes()
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate manifest field")
            d[k]=v
        return d
    m=json.loads(raw,object_pairs_hook=unique)
    if (not isinstance(m,dict) or type(m.get("schema")) is not int or m.get("schema")!=1 or m.get("state")!="PATHFIX_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED"
            or m.get("gpu_test")!="NOT_RUN" or not isinstance(m.get("test_id"),str)
            or not TEST.fullmatch(m["test_id"]) or not isinstance(m.get("files"),dict)
            or not 1<=len(m["files"])<=10000):
        raise ValueError("unsupported portable manifest schema/state")
    expected={};fold=set()
    for rel,entry in m["files"].items():
        p=safe_rel(rel)
        if p.parts[0] not in ROOTS:continue
        if rel.casefold() in fold:raise ValueError("case-colliding runtime file")
        fold.add(rel.casefold())
        if (not isinstance(entry,dict) or type(entry.get("bytes")) is not int or entry["bytes"]<0
                or not isinstance(entry.get("sha256"),str) or not HEX.fullmatch(entry["sha256"])):
            raise ValueError("invalid runtime manifest entry")
        expected[rel]={"bytes":entry["bytes"],"sha256":entry["sha256"]}
    if not set(REQUIRED)<=expected.keys():raise ValueError("missing required runtime files")
    actual=set()
    for folder in ROOTS:
        base=root/folder
        if link(base) or not base.is_dir():raise ValueError("missing or linked runtime directory")
        for p in base.rglob("*"):
            if link(p):raise ValueError("linked runtime member")
            if p.is_file():
                if not p.resolve(strict=True).is_relative_to(root):raise ValueError("runtime member escapes package")
                actual.add(p.relative_to(root).as_posix())
            elif not p.is_dir():raise ValueError("nonregular runtime member")
    if actual!=expected.keys():raise ValueError("runtime inventory mismatch")
    for rel,e in expected.items():
        p=root/rel
        if p.stat().st_size!=e["bytes"] or sha(p)!=e["sha256"]:
            raise ValueError("runtime content differs from manifest")
    digest=hashlib.sha256(json.dumps(expected,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return dict(schema=1,state="LOCAL_RUNTIME_MATCHES_MANIFEST",test_id=m["test_id"],
                manifest_sha256=hashlib.sha256(raw).hexdigest(),runtime_sha256=digest,
                files=len(expected),bytes=sum(e["bytes"] for e in expected.values()),
                limitation="Local content check only; no authentication of manifest or loaded DLLs, external driver or environment.")

def validate_record(value):
    """Validate recorded metadata, not the authenticity of a past run."""
    if value is None:return None
    if (not isinstance(value,dict) or type(value.get("schema")) is not int or value.get("schema")!=1 or value.get("state")!="LOCAL_RUNTIME_MATCHES_MANIFEST"
            or not isinstance(value.get("test_id"),str) or not TEST.fullmatch(value["test_id"])
            or type(value.get("files")) is not int or not len(REQUIRED)<=value["files"]<=10000
            or type(value.get("bytes")) is not int or value["bytes"]<=0):
        raise ValueError("invalid recorded runtime identity")
    for k in ("manifest_sha256","runtime_sha256"):
        if not isinstance(value.get(k),str) or not HEX.fullmatch(value[k]):
            raise ValueError("invalid recorded runtime digest")
    return value

def compare_records(a,b,allow_engine_change=False):
    a,b=validate_record(a),validate_record(b)
    if (a is None)!=(b is None):raise ValueError("cannot mix recorded and unrecorded runtime identities")
    if not allow_engine_change and a!=b:raise ValueError("runtime changed without explicit permission")
    return a,b
