"""Pinned gfx1151 Clang resource remarks for isolated research TUs.

Not runtime occupancy, hardware evidence or actual dispatcher admission.
No source paths or unrelated CI log contents in the report.
"""
import argparse,json,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion

# Only this exact resource remark format, with optional GitHub timestamp.
LINE=re.compile(r"^(?:\d{4}-\d\d-\d\dT[^ ]+Z )?.*?:(\d+):\d+:\s+(Function Name|TotalSGPRs|VGPRs|ScratchSize \[bytes/lane\]|Dynamic Stack|Occupancy \[waves/SIMD\]|SGPRs Spill|VGPRs Spill|LDS Size \[bytes/block\]):\s+([^\s]+)\s*$")
FIELDS={"TotalSGPRs":"sgpr","VGPRs":"vgpr","ScratchSize [bytes/lane]":"scratch_bytes_per_lane",
        "Dynamic Stack":"dynamic_stack","Occupancy [waves/SIMD]":"compiler_waves_per_simd",
        "SGPRs Spill":"sgpr_spill","VGPRs Spill":"vgpr_spill","LDS Size [bytes/block]":"lds_bytes_per_block"}
QSA={"original","grouped","ranked"}
MMVQ={"quantize","original_plan","original_narrow_2","original_narrow_4","native_unfused_r4","native_fused_r2"} | {
    f"mask_{c}_{w}_{compact}" for c in (2,4,8) for w,compact in ((3,0),(1,0),(1,1),(2,0),(2,1))} | {
    f"{family}_{c}_{fused}" for family in ("reuse","compact") for c in (2,4,8) for fused in (0,1)}

EXACT_PLAN={"qwen_original_8","qwen_original_2","qwen_original_4"} | {
    f"flash_original_{c}" for c in (2,4,8)} | {
    f"{family}_scan_{c}" for family in ("qwen","flash") for c in (2,4,8)} | {
    f"{family}_mask_{c}_{w}" for family in ("qwen","flash") for c in (2,4,8) for w in (1,2,3)}

def identify(symbol):
    if not re.fullmatch(r"_Z[A-Za-z0-9_]+",symbol):raise ValueError("invalid kernel symbol")
    for start,name in (("_Z30qsa_expand_complete_blocks_512","original"),("_Z11grouped_512","grouped"),
                       ("_Z10ranked_512","ranked"),("_ZN12q4r_upstreamL13quantize_q8_1","quantize"),
                       ("_ZN12q4r_upstreamL17q4r_q8_reuse_planE","original_plan"),
                       ("_ZN12q4r_upstreamL17mul_mat_vec_q_moeILNS_9ggml_typeE0ELi4ELb0E","native_unfused_r4"),
                       ("_ZN12q4r_upstreamL17mul_mat_vec_q_moeILNS_9ggml_typeE0ELi2ELb1E","native_fused_r2")):
        if symbol.startswith(start):return name
    for pattern,fmt in (
        (r"_ZN12q4r_upstreamL24q4r_q8_reuse_plan_narrowILi([24])EE", "original_narrow_{}"),
        (r"_Z9mask_planILi([248])ELi([123])ELb([01])EE","mask_{}_{}_{}"),
        (r"_Z12compact_mmvqILi([248])ELb([01])EE","compact_{}_{}"),
    ):
        m=re.match(pattern,symbol)
        if m:return fmt.format(*m.groups())
    m=re.match(r"_ZN12q4r_upstreamL17q4r_q8_reuse_mmvqILb([01])ELi([248])ELi8EE",symbol)
    if m:return f"reuse_{m[2]}_{m[1]}"
    if symbol.startswith("_ZL17q4r_q8_reuse_planPK"):return "qwen_original_8"
    m=re.match(r"_ZL24q4r_q8_reuse_plan_narrowILi([24])EE",symbol)
    if m:return f"qwen_original_{m[1]}"
    m=re.match(r"_ZL17q4r_flash_q8_planILi([248])EE",symbol)
    if m:return f"flash_original_{m[1]}"
    m=re.match(r"_Z11scan_directILi(256|512)ELi(8|10)ELi([248])EE",symbol)
    if m:
        if (m[1],m[2]) not in (("256","8"),("512","10")):raise ValueError("invalid planner family")
        return f"{'qwen' if m[1]=='256' else 'flash'}_scan_{m[3]}"
    m=re.match(r"_Z11mask_directILi(256|512)ELi(8|10)ELi([248])ELi([123])EE",symbol)
    if m:
        if (m[1],m[2]) not in (("256","8"),("512","10")):raise ValueError("invalid planner family")
        return f"{'qwen' if m[1]=='256' else 'flash'}_mask_{m[3]}_{m[4]}"
    raise ValueError("unrecognized resource kernel")

def parse(lines,kind):
    expected=QSA if kind=="qsa" else MMVQ if kind=="mmvq" else EXACT_PLAN if kind=="exact_plan" else None
    if expected is None:raise ValueError("invalid research kind")
    rows={};key=None;current={}
    def finish():
        if key is not None:
            if set(current)!=set(FIELDS.values()):raise ValueError("incomplete resource remark")
            rows[key]=current.copy()
    for line in lines:
        m=LINE.fullmatch(line.strip())
        if not m:continue
        field,value=m[2],m[3]
        if field=="Function Name":
            finish()
            key=identify(value);current={}
            if key not in expected or key in rows:raise ValueError("unexpected/duplicate resource kernel")
            continue
        if key is None:raise ValueError("resource field without function")
        field=FIELDS[field]
        if field in current:raise ValueError("duplicate resource field")
        if field=="dynamic_stack":
            if value not in ("True","False"):raise ValueError("invalid dynamic stack")
            current[field]=value=="True"
        else:
            if not re.fullmatch(r"\d{1,8}",value):raise ValueError("invalid resource value")
            current[field]=int(value)
    finish()
    if set(rows)!=expected:raise ValueError("incomplete kernel set")
    return dict(schema=1,state="COMPILER_RESOURCE_REMARKS_ONLY",kind=kind,kernels={k:rows[k] for k in sorted(rows)},
                limitations=["Static compiler remarks, not device execution or achieved occupancy.",
                             "Reported LDS may include compiler allocations not explicit in source.",
                             "No performance or dispatch inference; compare same source/toolchain and explicit changes."])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--kind",choices=("qsa","mmvq","exact_plan"),required=True)
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    result=summarize_file(a.log,lambda lines:parse(lines,a.kind));require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
