"""Separate Test22 package gate, preserving the historical reviewed export checks.

The source pin is checked in; actual artifact identity is acquired from the
successful exact CI run, never from a guessed ID or a mutable 'latest' URL.
"""
import argparse,copy,hashlib,json,re
from pathlib import Path
from candidate_policy import extract_engine,read,EXPECTED,SUPPLEMENT,SCOPE
from export_engine_test import validate
from package_portable import safe,sha,verify

EXTRA="research-final-source.json"
DECISION=(" Test22 research candidate: historical runtime/license review unchanged; "
          "additional final source attestation independently compared across runners. No GPU or portable acceptance.")
PIN_KEYS={"schema","test_id","engine_run","engine_commit","engine_branch","workflow_path","artifact_name","source_sha256","source_files"}

def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode()

def identity(pin,build):
    if (set(pin)!=PIN_KEYS or pin["schema"]!=1 or pin["test_id"]!="Test22"
        or pin["engine_branch"]!="test16-topk-ties" or pin["workflow_path"]!=".github/workflows/test22-engine-candidate.yml"
        or pin["artifact_name"]!="qwen4-rulith-engine-only-test22-research"
        or type(pin["engine_run"]) is not int or pin["engine_run"]<=0
        or not re.fullmatch(r"[0-9a-f]{40}",pin["engine_commit"])
        or not re.fullmatch(r"[0-9a-f]{64}",pin["source_sha256"])
        or pin["source_files"]!=39):
        raise ValueError("invalid Test22 source pin")
    if (set(build)!=PIN_KEYS|{"artifact_id","artifact_sha256","artifact_bytes"}
        or any(build[k]!=v for k,v in pin.items())
        or type(build["artifact_id"]) is not int or build["artifact_id"]<=0
        or not re.fullmatch(r"[0-9a-f]{64}",build["artifact_sha256"])
        or type(build["artifact_bytes"]) is not int or not 0<build["artifact_bytes"]<=512*1024**2):
        raise ValueError("invalid actual Test22 artifact pin")

def expected_policy(base,pin,lock,patches):
    record={"manifest_sha256":pin["source_sha256"],"project_commit":pin["engine_commit"],
            "engine_commit":lock["engine"]["commit"],"state":"EXACT_STAGED_RESEARCH_SOURCE"}
    extra=patches[EXTRA]
    if set(extra)!=set(record)|{"manifest","kind"} or any(extra[k]!=v for k,v in record.items()):
        raise ValueError("research source record mismatch")
    src=extra["manifest"]
    if (sha(canonical(src))!=pin["source_sha256"] or src.get("schema")!=1
        or src.get("state")!=record["state"] or src.get("project_commit")!=pin["engine_commit"]
        or src.get("engine_commit")!=lock["engine"]["commit"] or src.get("source_lock")!=lock
        or src.get("historical_policy_sha256")!=sha(canonical(base))
        or src.get("physical_gpu")!="NOT_RUN" or src.get("release") is not False
        or len(src["files"])!=pin["source_files"]):
        raise ValueError("research final source digest or identity mismatch")
    for rel,e in src["files"].items():
        safe(rel)
        if set(e)!={"sha256","bytes"} or not re.fullmatch(r"[0-9a-f]{64}",e["sha256"]) or type(e["bytes"]) is not int or e["bytes"]<=0:
            raise ValueError("invalid source file entry")
    reviewed=copy.deepcopy(base)
    reviewed["patches"][EXTRA]=record
    reviewed["decision"]+=DECISION
    reviewed["research_source"]=record
    return reviewed

def derive(candidate,historical,base,pin,build,lock):
    identity(pin,build)
    manifest_bytes=(candidate/"delivery-manifest.json").read_bytes()
    contract_bytes=(candidate/"runtime-contract.json").read_bytes()
    m,c=json.loads(manifest_bytes),json.loads(contract_bytes)
    e=read(candidate/SUPPLEMENT)
    reviewed=expected_policy(base,pin,lock,m["patches"])
    if (m.get("schema")!=1 or m.get("scope")!=SCOPE or m.get("project_commit")!=pin["engine_commit"]
        or c.get("project_commit")!=pin["engine_commit"] or m.get("source_lock")!=lock or c.get("source_lock")!=lock
        or historical["rocm_version"]!=lock["toolchain"]["rocm_version"]
        or m.get("reviewed_audit")!=base["reviewed_artifact"] or m.get("gpu_test")!="NOT_RUN"
        or m.get("runtime_redistribution")!="BLOCKED"
        or e.get("delivery_policy")!=reviewed or e.get("reviewed_fingerprints")!=base["fingerprints"]):
        raise ValueError("Test22 engine/export policy identity mismatch")
    validate(c,e,m["patches"],reviewed)
    if set(m["files"])!=EXPECTED-{"delivery-manifest.json"}:
        raise ValueError("unexpected manifest inventory")
    for rel,item in m["files"].items():verify((candidate/safe(rel)).read_bytes(),item)
    out=dict(historical)
    out.update(test_id="Test22",artifact_id=build["artifact_id"],artifact_run=pin["engine_run"],
               artifact_sha256=build["artifact_sha256"],artifact_bytes=build["artifact_bytes"],
               engine_commit=pin["engine_commit"],manifest_sha256=sha(manifest_bytes),
               contract_sha256=sha(contract_bytes),research_source_sha256=pin["source_sha256"],
               scope="Portable Test22 experimental diagnostic; exact final source and reviewed dependencies; GPU NOT_RUN; new opt-ins OFF.")
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","candidate","historical","base","pin","build","lock","out"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    pin,build=read(a.pin),read(a.build)
    identity(pin,build)
    if a.archive.stat().st_size!=build["artifact_bytes"]:raise ValueError("archive size mismatch")
    extract_engine(a.archive,build["artifact_sha256"],a.candidate)
    out=derive(a.candidate,read(a.historical),read(a.base),pin,build,read(a.lock))
    with a.out.open("x",encoding="utf-8") as f:json.dump(out,f,indent=2);f.write("\n")
    print("Q4R_TEST22_PORTABLE_POLICY PASS physical_gpu=NOT_RUN new_optins=OFF")

if __name__=="__main__":main()
