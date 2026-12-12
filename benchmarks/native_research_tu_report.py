"""Strict actual research object-only build evidence, never link or runtime proof."""
import argparse,json
from pathlib import Path
from native_research_build_report import require,keys,hexid,file_record,load

PINS={
    "gdn_alpha_dt":("GDN_ALPHA_DT_TU_ONLY","63e928e06380892f55b3de681a1b74470e154e7f8107da41a71189f6fb668360",
                    "4cf61fb13de4705cfe6bf6d80aaee85b0c9db8dec17829c71e8a804f0d59d2a9"),
    "hc_late_tail":("HC_LATE_TAIL_TU_ONLY","ab6621d51464307a2e650ad4390a684122130c0025e71160cdf49ab2e0733a8e",
                    "a1f739c70efb76c21e4c6f5a20640563a245a25e567859a212b02c27c9015854"),
    "hc_late_tail_deps":("HC_LATE_TAIL_DEPS_TU_ONLY","a1f739c70efb76c21e4c6f5a20640563a245a25e567859a212b02c27c9015854",
                         "96312f12e98e42278ea6f0cfdb919accb9662da3814dd423a3490c741533c695"),
    "fabric_alloc":("FABRIC_ALLOC_TU_ONLY","ab6621d51464307a2e650ad4390a684122130c0025e71160cdf49ab2e0733a8e",
                    "49073ddf616ff137c1d730e15e33b97337f8873974c3941990cb8e9669881d9f"),
}
FIELDS={"schema","scope","physical_gpu","model","portable_release","project_commit","original_source_sha256",
        "candidate_source_sha256","default","build_logs","original_object","candidate_object"}
def validate(report,kind,commit):
    require(kind in PINS and hexid(commit,40),"explicit expected candidate and project commit required")
    scope,base,candidate=PINS[kind]
    keys(report,FIELDS,"object-only report")
    require(type(report["schema"]) is int and report["schema"]==1 and report["scope"]==scope and report["project_commit"]==commit,
            "object report scope/identity mismatch")
    require(report["physical_gpu"]==report["model"]=="NOT_RUN" and report["portable_release"] is False and report["default"]=="OFF",
            "object build cannot qualify device/model/delivery")
    require(report["original_source_sha256"]==base and report["candidate_source_sha256"]==candidate,"exact source revision mismatch")
    keys(report["build_logs"],{"original","candidate"},"object build logs")
    for n in ("original","candidate"):
        file_record(report["build_logs"][n],n+" build log",log=True)
        file_record(report[n+"_object"],n+" object")
    require(report["original_object"]["sha256"]!=report["candidate_object"]["sha256"],"candidate object unchanged")
    return dict(schema=1,kind=kind,project_commit=commit,object_contract="PASS",server_link="NOT_RUN",
                runtime_version="NOT_RUN",physical_gpu="NOT_RUN",model="NOT_RUN",portable_release=False,
                artifact_authentication="NOT_PERFORMED")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",type=Path,required=True)
    p.add_argument("--kind",choices=PINS,required=True)
    p.add_argument("--commit",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=validate(load(a.evidence),a.kind,a.commit)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,sort_keys=True);f.write("\n")
if __name__=="__main__":main()
