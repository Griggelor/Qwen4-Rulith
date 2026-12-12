"""Independent byte/inventory check of the immutable Test18 package and audit.

No extraction of arbitrary paths, DLL loading, rebuilding or hardware claims.
"""
import argparse,collections,hashlib,hmac,json,re,stat,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"portable"))
from reexport_test18 import verified_copy,digest,NAME,INNER_SHA,INNER_SIZE
OUTER_SIZE=149582117
OUTER_SHA="8d1ab734716dd9f5f689833539f6bb99b7db447a50f50e443eb2a637c1d596c6"
AUDIT_SIZE=19708
AUDIT_SHA="bcf0ea9903e8e84a9ab9eeb5301edf6fb21a2a27860580a56b8a08433270f129"
MANIFEST="audit/portable-manifest.json"
POLICY="test18-policy.json"
AUDIT_MEMBERS={MANIFEST:(127746,"9da9df28a4926cadcf0c33d4f5c4bebc059193320453856410be2737fc56ab1c"),
               POLICY:(5578,"bb1a4f958bae47e821cd613db5aadda22bfefa6e6a84dd6126c62b6f17ad828c")}
ROOTS={"hip":272,"licenses":17,".kpack":2,"START_HIER.txt":1}
TOTAL=415014461
PACKAGE_COMMIT="5452220a14912f0e4afd2c32b8f03c035ba3cf6c"
ENGINE_COMMIT="2445082d5d181e6f42ff2c6f2b5732c04a5415fc"
def require(ok,msg):
    if not ok:raise ValueError(msg)
def strict_json(raw):
    def pairs(items):
        out={}
        for k,v in items:
            require(k not in out,"duplicate JSON key");out[k]=v
        return out
    def bad(_):raise ValueError("nonfinite JSON value")
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
def regular(item):
    return not item.is_dir() and not item.flag_bits&1 and stat.S_IFMT((item.external_attr>>16)&0xffff) in (0,stat.S_IFREG)
def inventory(z):
    infos=z.infolist()
    result={}
    folded=set()
    for i in infos:
        n=i.filename
        p=PurePosixPath(n)
        require(regular(i) and p.as_posix()==n and not p.is_absolute() and p.parts and
                all(x not in (".","..") and re.fullmatch(r"[A-Za-z0-9_.+-]+",x) for x in p.parts),
                "unsafe archive member")
        require(n.casefold() not in folded,"duplicate or case-colliding archive member")
        folded.add(n.casefold());result[n]=i
    return result
def load_audit(path):
    with path.open("rb") as f:
        require(digest(f,AUDIT_SIZE)==(AUDIT_SIZE,AUDIT_SHA),"audit outer mismatch")
        f.seek(0)
        with zipfile.ZipFile(f) as z:
            infos=inventory(z);require(set(infos)==set(AUDIT_MEMBERS),"audit member set mismatch")
            records={}
            for n,(size,sha) in AUDIT_MEMBERS.items():
                require(infos[n].file_size==size,"audit member size")
                with z.open(infos[n]) as src:raw=src.read(size+1)
                require(len(raw)==size and hashlib.sha256(raw).hexdigest()==sha,"audit member digest")
                records[n]=raw
        f.seek(0);require(digest(f,AUDIT_SIZE)==(AUDIT_SIZE,AUDIT_SHA),"audit changed while reading")
    return records
def check_files(z,files,embedded_manifest):
    infos=inventory(z)
    require(set(infos)==set(files)|{"portable-manifest.json"} and "portable-manifest.json" not in files,"payload inventory differs")
    m=infos["portable-manifest.json"]
    require(m.file_size==len(embedded_manifest),"embedded manifest size differs")
    with z.open(m) as f:raw=f.read(len(embedded_manifest)+1)
    require(hmac.compare_digest(raw,embedded_manifest),"embedded manifest bytes differ")
    total=0
    for name,e in files.items():
        require(isinstance(e,dict) and set(e)=={"sha256","bytes","origin"} and
                type(e["bytes"]) is int and e["bytes"]>=0 and re.fullmatch(r"[0-9a-f]{64}",e["sha256"]),
                "invalid manifest file record")
        item=infos[name];require(item.file_size==e["bytes"],"file size differs")
        with z.open(item) as f:got=digest(f,e["bytes"])
        require(got==(e["bytes"],e["sha256"]),"file digest differs")
        total+=e["bytes"]
    return total
def verify(archive,audit):
    raw=load_audit(audit)
    m=strict_json(raw[MANIFEST]);p=strict_json(raw[POLICY])
    require(m["schema"]==p["schema"]==1 and m["test_id"]==p["test_id"]=="Test18" and
            m["engine_commit"]==p["engine_commit"]==ENGINE_COMMIT and m["package_commit"]==PACKAGE_COMMIT and
            m["engine_artifact"]==p["artifact_id"]==16532979855 and p["artifact_run"]==48802853283 and
            p["artifact_sha256"]=="ea4566c0095e4a886cacac0ddd92ae5b972f5bb26a8d38147c80fb54cf8fe62d","audit identity mismatch")
    require(m["gpu_test"]=="NOT_RUN" and m["state"]=="PATHFIX_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED" and
            m["profile_probe"]["gpu_test"]=="NOT_RUN" and m["profile_probe"]["state"]=="NATIVE_HEADER_PROFILE_PROBE_PASS" and
            m["version_smoke"]["state"]=="PASS" and m["version_smoke"]["hostile_catalog_override"] is True,
            "original audit scope mismatch")
    require(m["pe"]["x64_pe_files"]==22 and m["pe"]["local_import_symbols_checked"]==4264 and
            m["pe"]["dynamic_loads"]=="NOT_FULLY_TESTED" and len(m["profile_probe"]["cases"])==50,
            "original audit counts mismatch")
    files=m["files"]
    require(len(files)==292 and collections.Counter(k.split("/")[0] for k in files)==ROOTS and
            {k for k in files if k.startswith(".kpack/")}=={".kpack/blas_lib_gfx1151.kpack",".kpack/solver_lib_gfx1151.kpack"},
            "expected portable layout differs")
    with tempfile.TemporaryDirectory() as d:
        inner=Path(d)/NAME
        verified_copy(archive,inner,outer_size=OUTER_SIZE,outer_sha=OUTER_SHA)
        with zipfile.ZipFile(inner) as z:
            require(check_files(z,files,raw[MANIFEST])==TOTAL,"total payload mismatch")
    return dict(schema=1,state="EXACT_ARCHIVE_AND_ORIGINAL_AUDIT_BYTES_PASS",
                original_run=48810593582,original_artifact=16535602272,preserved_run=48967657965,
                preserved_artifact=16613663548,original_audit_artifact=16536027052,
                outer_sha256=OUTER_SHA,inner_sha256=INNER_SHA,inner_bytes=INNER_SIZE,
                audit_sha256=AUDIT_SHA,manifest_sha256=AUDIT_MEMBERS[MANIFEST][1],
                files_verified=292,embedded_manifest_verified=True,total_payload_bytes=TOTAL,roots=ROOTS,
                original_header_cases=50,original_pe_files=22,original_import_symbols=4264,
                native_execution="NOT_RUN_IN_THIS_CHECK",physical_gpu="NOT_RUN",model="NOT_RUN",new_release=False)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",required=True,type=Path);p.add_argument("--audit",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    result=verify(a.archive,a.audit)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,sort_keys=True);f.write("\n")
    print("Q4R_TEST18_INDEPENDENT_INVENTORY PASS files=292 payload_bytes=415014461 embedded_manifest=EXACT physical_gpu=NOT_RUN")
if __name__=="__main__":main()
