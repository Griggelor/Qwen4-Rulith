"""Summarize numeric Q4R markers from private logs; never copy raw lines."""
import argparse
import collections
import json
import re
from pathlib import Path
from benchmark_modes import DFLASH_MODES, DFLASH_SPLIT, DUAL_MODE, verify_limit
from runtime_evidence import RuntimeEvidence
from speculation_budget import DualCycleEvidence
from qsa_work_model import estimate as estimate_qsa_work
from log_triage import LogTriage
from gpu_timeline import TimelineEvidence
from direct_scan_report import DirectScanEvidence
from qsa_rank_native_report import RankNativeEvidence
from gdn_alpha_native_report import GdnAlphaEvidence
from hc_late_tail_report import HcLateTailEvidence
from fabric_alloc_report import FabricAllocEvidence
from test19_evidence import Test19Evidence
from test20_evidence import FreshScoreEvidence
from test21_evidence import Test21Evidence
from test26_evidence import Test26Evidence
from test25_evidence import Test25Evidence
from test24_evidence import Test24Evidence
from test23_evidence import Test23Evidence
from test22_evidence import Test22Evidence

RESET = re.compile(r"Q4R_ADAPT reset ctx=(\d{1,9}) band=([0-4]) sampled=([01])$")
CAP = re.compile(r"Q4R_ADAPT cap=([1-4]) max=([2-4]) probe=([01]) tok_ms=(-?\d{1,6}\.\d{4}),(-?\d{1,6}\.\d{4}),(-?\d{1,6}\.\d{4}),(-?\d{1,6}\.\d{4}) samples=(\d{1,3}),(\d{1,3}),(\d{1,3}),(\d{1,3}) step=(\d{1,16})$")
DFLASH_CAP = re.compile(r"Q4R_DFLASH_ADAPT cap=([1-7]) max=([2-7]) probe=([01]) tok_ms=" +
    ",".join([r"(-?\d{1,6}\.\d{4})"]*7) + " samples=" + ",".join([r"(\d{1,3})"]*7) + r" step=(\d{1,16})$")
WIDTH = re.compile(r"Q4R_DFLASH_WIDTH configured=([1-7]) requested=([1-7]) actual=([1-7])$")
GRAPH = re.compile(r"Q4R_GRAPH (trunk|mtp|qsa) layer=(-?\d{1,6}) route=(selected|dense|dense_shortcut|dense_no_index|store_only|store_only_no_index|gather|direct_indices|masked) batch=(\d{1,9})(?: [a-z_]+=-?\d{1,12})*$")
BACKEND = re.compile(r"Q4R_BACKEND fattn route=(gather|qsa|tile|vec|mma_f16|mma-f16|mma|vector|fused_gather|fused_gather_tile) device=(\d{1,6}) sample=(\d{1,3})(?: [a-z_0-9]+=-?\d{1,12})*$")
PROFILE_FIELDS = ("schema", "eligible", "target", "head", "mtp_only", "slots", "mmproj", "adapt", "history", "master", "ctx", "batch", "ubatch", "kv_k", "kv_v", "draft_k", "draft_v", "gpu_layers", "draft_max", "qsa_env", "gather_env", "share_env", "mtp_qsa_env")
PROFILE = re.compile(r"Q4R_PROFILE " + " ".join(k + r"=(-?\d{1,9})" for k in PROFILE_FIELDS) + "$")
QSA_PROFILE = re.compile(r"Q4R_QSA_PROFILE eligible=([01]) automatic=([01]) mtp_qsa=([01]) indexshare=([01]) nextn=(\d{1,4})$")
DFLASH = re.compile(r"Q4R_DFLASH_FEATURE mixed=([01]) selector=(\d{1,5}) layers=(\d{1,5}) block=(\d{1,5}) causal=([01])$")
FEATURE_BATCH = re.compile(r"Q4R_DFLASH_FEATURE_BATCH rows=([1-9][0-9]{0,8}) layers=5 chunks=([1-9][0-9]{0,8})$")
DUAL_READY = re.compile(r"Q4R_DUAL_READY contexts=2 drivers=2 ready=1 resident=1$")
DUAL_CYCLE = re.compile(r"Q4R_DUAL_CYCLE owner=([0-2]) width=([0-7]) proposed=([0-7]) accepted=([0-7]) emitted=([1-8]) ctx=([0-9]{1,9}) us=([1-9][0-9]{0,15})$")
RING_PREFILL = re.compile(r"Q4R_DFLASH_RING_PREFILL requested=1 active=([01]) window=([0-9]{1,5}) floor=([0-9]{1,9}) prompt=([1-9][0-9]{0,8})$")
SWA_TRIM = re.compile(r"Q4R_DFLASH_SWA_TRIM active=1 window=2048 prefix=([1-9][0-9]{0,8})$")
ANCHOR = re.compile(r"Q4R_DFLASH_ANCHOR skipped=1 rows=([2-8]) projected=([1-7])$")
FLASH_COMPACT = re.compile(r"Q4R_FLASH_COMPACT_MOE type=(2|6|8|12|13|14) J=(16|32|48|64|128) tokens=(\d{1,5}) K=2560 M=640 experts=512 picks=10 rect_blocks=([1-9]\d{0,9}) compact_blocks=([1-9]\d{0,9})$")
MOE_SCAN = re.compile(r"Q4R_MOE_DESCRIPTOR_SCAN active=1 experts=(256|512) J=(16|32|48|64|128) slots=([1-9]\d{0,6})$")
MOE_SCAN_CHECK = re.compile(r"Q4R_MOE_DESCRIPTOR_SCAN_CHECK pass=1 experts=(256|512) J=(16|32|48|64|128)$")
MOE_DEFAULTS = re.compile(r"Q4R_MOE_DEFAULTS schema=1 family=([0-2]) compact=([01]) scan=([01])$")
Q8_COMPACT = re.compile(r"Q4R_Q8_COMPACT_MOE J=([1-9][0-9]{0,3}) tokens=(\d{1,5}) K=(\d{1,5}) M=(\d{1,5}) experts=256 picks=8 rect_blocks=([1-9][0-9]{0,9}) compact_blocks=([1-9][0-9]{0,9})$")
Q8_REUSE = re.compile(r"Q4R_Q8_EXPERT_REUSE active=1 tokens=([2-8]) K=(\d{1,5}) M=(\d{1,5}) experts=256 picks=8 fused=([01]) shared=([01])$")
Q8_CHECK = re.compile(r"Q4R_Q8_EXPERT_REUSE_CHECK pass=1 fused=([01]) shared=([01])$")
Q8_NARROW = re.compile(r"Q4R_Q8_REUSE_NARROW active=1 tokens=([2-4]) capacity=([24]) fused=([01]) shared=([01])$")
Q8_NARROW_CHECK = re.compile(r"Q4R_Q8_REUSE_NARROW_CHECK pass=1 capacity=([24]) fused=([01]) shared=([01])$")
QSA_DIRECT = re.compile(r"Q4R_QSA_DIRECT_PREFILL active=1 blocks=(\d{1,5}) queries=(\d{1,4}) avoided_f32_gather_bytes=(\d{1,10})$")
QSA_CHECK = re.compile(r"Q4R_QSA_DIRECT_PREFILL_CHECK pass=1$")
QSA_WAVE32 = re.compile(r"Q4R_QSA_WAVE32_DECODE active=1 blocks=(\d{1,5}) queries=([1-8]) waves_per_block=8$")
QSA_WAVE32_CHECK = re.compile(r"Q4R_QSA_WAVE32_DECODE_CHECK pass=1$")
PERF_AUTO = re.compile(r"Q4R_PERF_AUTO schema=1 family=([0-2]) master=(-2|-1|0|1) requested=([0-9]{1,10}) added=([0-9]{1,10}) effective=([0-9]{1,10}) explicit=([0-9]{1,10}) mtp=([01]) dflash=([01])$")
PLE_SMALL = re.compile(r"Q4R_PLE_SMALL active=1 kind=(scratch|direct) rows=([1-9][0-9]?) row_bytes=([1-9][0-9]{0,3})$")
PLE_IO = re.compile(r"Q4R_PLE_IO_POOL active=1 reused=1 slots=([1-9][0-9]?) rows=([1-9][0-9]?)$")
PLE_TAIL = re.compile(r"Q4R_PLE_TAIL reused=1 rows=([1-9][0-9]{0,8}) row_bytes=([1-9][0-9]{0,5})$")
PLE_HASH = re.compile(r"Q4R_PLE_HASH_PREFIX active=1 stage=(prefetch|input) tokens=([1-9][0-9]{0,8}) heads=([1-9][0-9]{0,2})$")
COPY = re.compile(r"Q4R_MTP_COPY skipped=1 ctx=(\d{1,9})$")
SHARE = re.compile(r"Q4R_GRAPH (mtp_share|mtp_catchup) layer=(-?\d{1,6})(?: capture=([01]))? batch=(\d{1,9}) idx_cells=(\d{1,9})$")
# Only known field names and numeric values are emitted. Prefixes and raw log text are discarded.
GRAPH_FIELDS = ("query", "streams", "kv_cells", "selected", "idx_cells", "width", "ratio", "min_batch", "k_type", "v_type", "gather_on", "gather_ok", "gather_max", "direct", "sparse_max", "fa", "offload", "v_trans", "head")
BACKEND_FIELDS = ("q0", "q1", "q2", "q3", "k1", "k2", "k_type", "v_type", "mask", "indices", "gather_rows")
NUMBER = re.compile(r"\b([a-z_0-9]+)=(-?\d{1,12})(?= |$)")
MAX_SAMPLES = 128
TOPK_PHASES = ("topk-tie-scan","topk-tie-scan-check")
AUTO_LOWBIT_PHASES = ("auto-profile-lowbit","auto-profile-lowbit-check")
FLASH_LOWBIT_PHASES = ("flash-lowbit-reuse","flash-lowbit-reuse-check")
TEST15_PHASES = AUTO_LOWBIT_PHASES + FLASH_LOWBIT_PHASES
AUTO_INTEGER_PHASES = ("auto-profile-integer","auto-profile-integer-check") + AUTO_LOWBIT_PHASES
DPP_PHASES = ("qsa-dpp-decode","qsa-dpp-decode-check","qsa-pair-dpp","qsa-pair-dpp-check")
FLASH_Q8_PHASES = ("flash-q8-reuse","flash-q8-reuse-check")
TEST14_PHASES = AUTO_INTEGER_PHASES + DPP_PHASES + FLASH_Q8_PHASES
COMPACT_TILE_WIDTHS = (16,32,48,64,128)
COMPACT_TILE_PHASES = tuple(f"{prefix}-compact-j{j}" for prefix in ("q8","flash") for j in COMPACT_TILE_WIDTHS)
AUTO_PAIR_PHASES = ("auto-profile-pair","auto-profile-pair-check") + AUTO_INTEGER_PHASES
PAIR_PHASES = ("qsa-pair-decode","qsa-pair-decode-check","qsa-pair-dpp","qsa-pair-dpp-check")
TEST13_PHASES = AUTO_PAIR_PHASES + PAIR_PHASES
AUTO_RUNTIME_PHASES = ("auto-profile-runtime","auto-profile-runtime-check") + AUTO_PAIR_PHASES
TAIL_PHASES = ("q8-compact-tail","q8-compact-tail-check","flash-compact-tail","flash-compact-tail-check")
TEST12_PHASES = AUTO_RUNTIME_PHASES + TAIL_PHASES + ("sampler-clone-skip",)
AUTO_MOE_PHASES = ("auto-profile-moe", "auto-profile-moe-check") + AUTO_RUNTIME_PHASES
AUTO_PROFILE_PHASES = ("auto-profile", "auto-profile-check") + AUTO_MOE_PHASES


# Ordinary Test17 logs: strict enum, field order and numeric bounds from the native format strings.
QSA_GRAPH_FIELDS = ("layer","cells","selected","queries","streams","gather_on","gather_ok","gather_max","fa","offload","k_type","v_type","v_trans","head")
QSA_SCORE_FIELDS = ("blocks","queries","variant","enabled","rdna35","wave","layout","membership","bench","dpp")
QSA_GRAPH_ROUTE = re.compile(r"Q4R_QSA_GRAPH schema=1 route=(gather|direct_indices|masked) layer=(-?\d{1,6}) cells=([1-9]\d{0,8}) selected=([1-9]\d{0,8}) queries=([1-9]\d{0,8}) streams=([1-9]\d{0,8}) gather_on=([01]) gather_ok=([01]) gather_max=(-?\d{1,9}) fa=([01]) offload=([01]) k_type=(\d{1,3}) v_type=(\d{1,3}) v_trans=([01]) head=([1-9]\d{0,5})$")
QSA_SCORE_ROUTE = re.compile(r"Q4R_QSA_SCORE_DISPATCH schema=1 route=(legacy|wave32|wave32_pair) blocks=([1-9]\d{0,8}) queries=([1-9]\d{0,8}) variant=(-?\d{1,4}) enabled=([01]) rdna35=([01]) wave=(\d{1,3}) layout=(-?\d{1,4}) membership=([01]) bench=(-?\d{1,4}) dpp=([01])$")
QSA_RESTORE_LAYOUT = re.compile(r"Q4R_QSA_RESTORE_LAYOUT schema=1 ranked=1$")


QSA_GRAPH_V2 = re.compile(QSA_GRAPH_ROUTE.pattern.replace("schema=1 route=", "schema=2 role=(target|mtp) route="))
QSA_SCORE_V2 = re.compile(QSA_SCORE_ROUTE.pattern.replace("schema=1 route=", "schema=2 role=(target|mtp|unknown) route="))
QSA_SELECT = re.compile(r"Q4R_QSA_SELECT schema=1 role=(target|mtp) route=(selected|dense_shortcut|dense|dense_no_index|store_only|store_only_no_index) layer=(\d{1,6}) cells=(\d{1,9}) batch=([1-8]) ratio=(\d{1,9}) width=(\d{1,9}) min_batch=(-?\d{1,9})$")
QSA_SCORE_GRAPH = re.compile(r"Q4R_QSA_SCORE_GRAPH schema=1 role=(target|mtp) route=(wmma|matmul) blocks=([1-9]\d{0,8}) queries=([1-9]\d{0,8}) cache=([01]) compact=([01])$")
QSA_MATCH = re.compile(r"Q4R_QSA_MATCH schema=1 role=(target|mtp) stage=(gather|matmul) route=(decode|direct_prefill|check|idx_score|declined|device) blocks=([1-9]\d{0,8}) qrows=(\d{1,9})$")


def qsa_cell_band(cells):
    return sum(cells > n for n in (65536,131072,262144,327680))


def qsa_block_band(b):
    return sum((b >= 2048,b >= 8192,b >= 32768,b > 65536))


def qsa_route_marker(s):
    """Bounded samples only, not a census or request/launch attribution."""
    for pattern, kind, fields, has_role in (
            (QSA_GRAPH_ROUTE,"graph",QSA_GRAPH_FIELDS,False),
            (QSA_GRAPH_V2,"graph",QSA_GRAPH_FIELDS,True),
            (QSA_SCORE_ROUTE,"score_dispatch",QSA_SCORE_FIELDS,False),
            (QSA_SCORE_V2,"score_dispatch",QSA_SCORE_FIELDS,True)):
        m=pattern.fullmatch(s)
        if not m:
            continue
        role=m[1] if has_role else None
        route=m[2] if has_role else m[1]
        row=dict(zip(fields,map(int,m.groups()[2 if has_role else 1:])))
        if kind=="score_dispatch" and route=="legacy" and row["dpp"]:
            return None
        band=qsa_cell_band(row["cells"]) if kind=="graph" else qsa_block_band(row["blocks"])
        width="single" if row["queries"]==1 else "multi"
        if role is not None:
            row["role"]=role
        return f"qsa.{kind}."+(role+"." if role else "")+f"{route}.band{band}.{width}",row
    m=QSA_SELECT.fullmatch(s)
    if m:
        role,route=m[1],m[2]
        row=dict(zip(("layer","cells","batch","ratio","width","min_batch"),map(int,m.groups()[2:])),role=role)
        if role=="target" and route not in ("selected","dense_shortcut","dense_no_index"):
            return None
        if role=="mtp" and route=="dense_shortcut":
            return None
        if route.endswith("no_index") and any(row[k] for k in ("cells","ratio","width","min_batch")):
            return None
        width="single" if row["batch"]==1 else "multi"
        return f"qsa.select.{role}.{route}.band{qsa_cell_band(row['cells'])}.{width}",row
    m=QSA_SCORE_GRAPH.fullmatch(s)
    if m:
        role,route=m[1],m[2]
        row=dict(zip(("blocks","queries","cache","compact"),map(int,m.groups()[2:])),role=role)
        width="single" if row["queries"]==1 else "multi" if row["queries"]<=8 else "prefill"
        return f"qsa.score_graph.{role}.{route}.band{qsa_block_band(row['blocks'])}.cache{row['cache']}.compact{row['compact']}.{width}",row
    m=QSA_MATCH.fullmatch(s)
    if m:
        role,stage,route=m[1],m[2],m[3]
        blocks,qrows=map(int,m.groups()[3:])
        if stage=="gather":
            if route=="idx_score" or (qrows==0)!=(route in ("declined","device")):
                return None
        elif route not in ("idx_score","declined","device") or qrows==0:
            return None
        width="unknown" if qrows==0 else "qrows4" if qrows<=4 else "qrows32" if qrows<=32 else "qrows_gt32"
        return f"qsa.match.{role}.{stage}.{route}.band{qsa_block_band(blocks)}.{width}",dict(role=role,blocks=blocks,qrows=qrows)
    return None


def q8_geometry(k, m, alignment):
    inner = m if k == 2048 else k if m == 2048 else 0
    return 256 <= inner <= 2048 and inner % alignment == 0


def summarize(lines):
    counts = collections.Counter()
    runtime=RuntimeEvidence()
    dual_cycles=DualCycleEvidence()
    triage=LogTriage()
    timeline=TimelineEvidence()
    direct_scan=DirectScanEvidence()
    rank_native=RankNativeEvidence()
    gdn_alpha=GdnAlphaEvidence()
    hc_late_tail=HcLateTailEvidence()
    fabric_alloc=FabricAllocEvidence()
    test19=Test19Evidence()
    fresh=FreshScoreEvidence()
    t21=Test21Evidence()
    t26=Test26Evidence()
    t25=Test25Evidence()
    t24=Test24Evidence()
    t23=Test23Evidence()
    t22=Test22Evidence()
    records = collections.deque(maxlen=MAX_SAMPLES)
    last_shapes = {}
    resets = 0
    caps = 0
    dflash2_mixed = False
    dflash_caps = 0
    widths = set()
    qsa_scoped = False
    ignored_markers = 0
    for line in lines:
        # Logs may have logger prefixes; never return prefixes or any input substrings except parsed enums.
        if len(line) > 8192:
            continue
        triage.observe_line(line)
        fresh.observe(line)
        t21.observe(line)
        t26.observe(line)
        t25.observe(line)
        t24.observe(line)
        t23.observe(line)
        t22.observe(line)
        timeline.consume(line)
        marker = line.find("Q4R_")
        if marker < 0:
            continue
        s = line[marker:].strip()
        if t26.consume(s) or t25.consume(s) or t24.consume(s) or t23.consume(s) or t22.consume(s) or t21.consume(s) or fresh.consume(s) or test19.consume(s):
            continue
        if s.startswith("Q4R_FABRIC_ALLOC"):
            try:
                fabric_alloc.consume(s)
            except ValueError:
                counts["fabric.alloc_invalid"]+=1
                ignored_markers+=1
            continue
        if s.startswith(("Q4R_HC_LATE_TAIL_NATIVE","Q4R_HC_LATE_TAIL_DEP")):
            if s.startswith("Q4R_HC_LATE_TAIL_NATIVE_CHECK mismatch"):
                counts["kernel.parity_failure"]+=1
            try:
                hc_late_tail.consume(s)
            except ValueError:
                counts["hc.late_tail_native_invalid"]+=1
                ignored_markers+=1
            continue
        if s.startswith(("Q4R_GDN_ALPHA_NATIVE","Q4R_GDN_ALPHA_DT_DEP")):
            if s.startswith("Q4R_GDN_ALPHA_NATIVE_CHECK mismatch"):
                counts["kernel.parity_failure"]+=1
            try:
                gdn_alpha.consume(s)
            except ValueError:
                counts["gdn.alpha_native_invalid"]+=1
                ignored_markers+=1
            continue
        if s.startswith("Q4R_QSA_RANK_NATIVE"):
            if s.startswith("Q4R_QSA_RANK_NATIVE_CHECK mismatch"):
                counts["kernel.parity_failure"]+=1
            try:
                rank_native.consume(s)
            except ValueError:
                counts["qsa.rank_native_invalid"]+=1
                ignored_markers+=1
            continue
        if s.startswith("Q4R_Q8_DIRECT_SCAN"):
            if s.startswith("Q4R_Q8_DIRECT_SCAN_PLAN_CHECK mismatch"):
                counts["kernel.parity_failure"]+=1
            try:
                direct_scan.consume(s)
            except ValueError:
                counts["q8.direct_scan_invalid"]+=1
                ignored_markers+=1
            continue
        if s.startswith("Q4R_TOPK_TIE_SCAN_CHECK mismatch "):
            counts["kernel.parity_failure"]+=1
            continue
        event=runtime.consume(s)
        if event is not None:
            key,row=event
            triage.observe_runtime(key,row)
            counts[key]+=1
            if row:
                last_shapes[key]=row
            continue
        if s.startswith(("Q4R_Q8_EXPERT_REUSE_CHECK mismatch ", "Q4R_QSA_DIRECT_PREFILL_CHECK mismatch ",
                         "Q4R_QSA_WAVE32_DECODE_CHECK mismatch ", "Q4R_MOE_DESCRIPTOR_SCAN_CHECK mismatch ")):
            counts["kernel.parity_failure"] += 1
            continue
        if s.startswith(("Q4R_QSA_GRAPH ", "Q4R_QSA_SCORE_DISPATCH ", "Q4R_QSA_SELECT ",
                         "Q4R_QSA_SCORE_GRAPH ", "Q4R_QSA_MATCH ")):
            route = qsa_route_marker(s)
            if route is None:
                counts["qsa.route_invalid"] += 1
                ignored_markers += 1
            else:
                key,row = route
                counts[key] += 1
                last_shapes[key] = row
            continue
        if s.startswith("Q4R_QSA_RESTORE_LAYOUT "):
            if QSA_RESTORE_LAYOUT.fullmatch(s):
                counts["qsa.restore_layout_ranked"] += 1
                triage.followthrough.ranked()
            else:
                counts["qsa.route_invalid"] += 1
                ignored_markers += 1
            continue
        m=FLASH_COMPACT.fullmatch(s)
        if m:
            kind,j,tokens,rect,compact=map(int,m.groups())
            if 16<=tokens<=32768:
                key=f"flash.compact.{kind}"
                counts[key]+=1
                counts[f"compact.tile.flash.{j}"]+=1
                last_shapes[key]=dict(type=kind,J=j,tokens=tokens,K=2560,M=640,rect_blocks=rect,compact_blocks=compact)
                continue
        m=MOE_SCAN.fullmatch(s)
        if m:
            experts,j,slots=map(int,m.groups())
            picks=8 if experts==256 else 10
            if experts+(16*picks+j-1)//j<=slots<=experts+(32768*picks+j-1)//j:
                key=f"moe.scan.{experts}.{j}"
                counts[key]+=1
                last_shapes[key]=dict(experts=experts,J=j,slots=slots)
                continue
        m=MOE_SCAN_CHECK.fullmatch(s)
        if m:
            counts[f"moe.scan_check.{m[1]}.{m[2]}"]+=1
            continue
        m=MOE_DEFAULTS.fullmatch(s)
        if m:
            family,compact,scan=map(int,m.groups())
            counts["moe.defaults"]+=1
            last_shapes["moe.defaults"]=dict(family=family,compact=compact,scan=scan)
            continue
        if s.startswith("Q4R_MOE_DEFAULTS"):
            counts["moe.defaults_invalid"]+=1
            ignored_markers+=1
            continue
        m = Q8_COMPACT.fullmatch(s)
        if m:
            j, tokens, k, n, rect, compact = map(int,m.groups())
            if 16 <= tokens <= 32768 and q8_geometry(k,n,256):
                counts["q8.compact_moe"] += 1
                counts[f"compact.tile.q8.{j}"]+=1
                last_shapes["q8.compact_moe"] = dict(J=j,tokens=tokens,K=k,M=n,rect_blocks=rect,compact_blocks=compact)
                continue
        m = Q8_REUSE.fullmatch(s)
        if m:
            tokens,k,n,fused,shared = map(int,m.groups())
            if shared <= fused and q8_geometry(k,n,32):
                key = "q8.reuse.fused" if fused else "q8.reuse.unfused"
                counts[key] += 1
                if shared:
                    counts["q8.reuse.shared"] += 1
                last_shapes[key] = dict(tokens=tokens,K=k,M=n,fused=fused,shared=shared)
                continue
        m = Q8_CHECK.fullmatch(s)
        if m:
            fused,shared = map(int,m.groups())
            if shared <= fused:
                counts["q8.check.fused" if fused else "q8.check.unfused"] += 1
                if shared:
                    counts["q8.check.shared"] += 1
                continue
        m = Q8_NARROW.fullmatch(s)
        if m:
            tokens, capacity, fused, shared = map(int,m.groups())
            if capacity == (2 if tokens == 2 else 4) and shared <= fused:
                kind = "shared" if shared else "fused" if fused else "unfused"
                key = f"q8.narrow.c{capacity}.{kind}"
                counts[key] += 1
                last_shapes[key] = dict(tokens=tokens,capacity=capacity,fused=fused,shared=shared)
                continue
        m = Q8_NARROW_CHECK.fullmatch(s)
        if m:
            capacity, fused, shared = map(int,m.groups())
            if shared <= fused:
                kind = "shared" if shared else "fused" if fused else "unfused"
                counts[f"q8.narrow_check.c{capacity}.{kind}"] += 1
                continue
        m = QSA_DIRECT.fullmatch(s)
        if m:
            blocks,queries,avoided = map(int,m.groups())
            if 512 <= blocks <= 65536 and 64 <= queries <= 2048 and avoided == blocks*128*4:
                counts["qsa.direct_prefill"] += 1
                last_shapes["qsa.direct_prefill"] = dict(blocks=blocks,queries=queries,avoided_f32_gather_bytes=avoided)
                continue
        if QSA_CHECK.fullmatch(s):
            counts["qsa.direct_check"] += 1
            continue
        m = QSA_WAVE32.fullmatch(s)
        if m:
            blocks, queries = map(int,m.groups())
            if 2048 <= blocks <= 65536:
                counts["qsa.wave32_decode"] += 1
                last_shapes["qsa.wave32_decode"] = dict(blocks=blocks,queries=queries,waves_per_block=8)
                continue
        if QSA_WAVE32_CHECK.fullmatch(s):
            counts["qsa.wave32_check"] += 1
            continue
        m = PERF_AUTO.fullmatch(s)
        if m:
            family,master,requested,added,effective,explicit,mtp,dflash=map(int,m.groups())
            wanted=(0 if family==0 or master not in (-1,1) else
                    0xffff007f if family==2 else 0xffff07ff|(2048 if mtp else 0)|(61440 if dflash else 0))
            if (requested==wanted and not added&explicit and added|explicit==requested
                    and not effective&~requested and added&effective==added
                    and (family==1 or not(mtp or dflash)) and not(mtp and dflash)):
                counts["perf.auto"]+=1
                last_shapes["perf.auto"]=dict(family=family,master=master,requested=requested,
                                             added=added,effective=effective,explicit=explicit,mtp=mtp,dflash=dflash)
                continue
        if s.split(None,1)[0]=="Q4R_PERF_AUTO":
            counts["perf.auto_invalid"]+=1
            ignored_markers+=1
            continue
        m = PLE_SMALL.fullmatch(s)
        if m:
            kind,rows,rb=m[1],int(m[2]),int(m[3])
            if 1<=rows<=63 and 1<=rb<=4096:
                key="ple.small."+kind
                counts[key]+=1
                last_shapes[key]=dict(rows=rows,row_bytes=rb)
                continue
        m = PLE_IO.fullmatch(s)
        if m:
            slots, rows = map(int,m.groups())
            if rows <= 63 and slots == min(rows,16):
                counts["ple.io_reuse"] += 1
                last_shapes["ple.io_reuse"] = dict(slots=slots,rows=rows)
                continue
        m = PLE_TAIL.fullmatch(s)
        if m:
            rows, rb = map(int,m.groups())
            if rows <= 16777216 and 4 <= rb <= 65536 and rb % 4 == 0:
                counts["ple.tail_reuse"] += 1
                last_shapes["ple.tail_reuse"] = dict(rows=rows,row_bytes=rb)
                continue
        m = PLE_HASH.fullmatch(s)
        if m:
            stage, tokens, heads = m[1],int(m[2]),int(m[3])
            if tokens <= 1048576 and heads <= 128:
                key = "ple.hash."+stage
                counts[key] += 1
                last_shapes[key] = dict(tokens=tokens,heads=heads)
                continue
        m = PROFILE.fullmatch(s)
        if m:
            profile = dict(zip(PROFILE_FIELDS, map(int, m.groups())))
            if profile["schema"] == 1:
                counts["profile"] += 1
                last_shapes["profile"] = profile
                continue
        m = QSA_PROFILE.fullmatch(s)
        if m:
            eligible, automatic, qsa, share, nextn = map(int,m.groups())
            if automatic <= eligible and (not eligible or nextn > 0):
                counts["qsa.profile"] += 1
                last_shapes["qsa.profile"] = dict(eligible=eligible,automatic=automatic,mtp_qsa=qsa,indexshare=share,nextn=nextn)
                qsa_scoped |= bool(eligible and automatic and qsa and share and nextn)
                continue
        m = DFLASH.fullmatch(s)
        if m:
            mixed, selector, layers, block, causal = map(int, m.groups())
            counts["dflash.feature"] += 1
            last_shapes["dflash.feature"] = dict(mixed=mixed, selector=selector, layers=layers, block=block, causal=causal)
            dflash2_mixed = (mixed, selector, layers, block, causal) == (1,16,5,8,1)
            continue
        m = FEATURE_BATCH.fullmatch(s)
        if m:
            rows,chunks = map(int,m.groups())
            if chunks <= rows:
                counts["dflash.feature_batch"] += 1
                last_shapes["dflash.feature_batch"] = dict(rows=rows,layers=5,chunks=chunks)
                continue
        if DUAL_READY.fullmatch(s):
            counts["dual.ready"] += 1
            continue
        m = DUAL_CYCLE.fullmatch(s)
        if m:
            owner,width,proposed,accepted,emitted,ctx,us=map(int,m.groups())
            if ((owner==0 and width==0) or (owner!=0 and width>0)) and accepted<=proposed<=width and emitted<=accepted+1:
                key=f"dual.owner{owner}"
                counts[key] += 1
                if proposed:
                    counts[key+".proposed"] += 1
                last_shapes[key] = dict(width=width,proposed=proposed,accepted=accepted,emitted=emitted,ctx=ctx,us=us)
                records.append(dict(kind="dual_cycle",owner=owner,**last_shapes[key]))
                dual_cycles.consume(owner,width,proposed,accepted,emitted,ctx,us)
                continue
        m = RING_PREFILL.fullmatch(s)
        if m:
            active,window,floor,prompt=map(int,m.groups())
            if active==1 and window==2048 and floor>0 and floor==prompt-2112:
                counts["dflash.ring_prefill"] += 1
                last_shapes["dflash.ring_prefill"] = dict(window=window,floor=floor,prompt=prompt)
                continue
            if active==0 and floor==0:
                counts["dflash.ring_inactive"] += 1
                continue
        m = SWA_TRIM.fullmatch(s)
        if m:
            counts["dflash.swa_trim"] += 1
            last_shapes["dflash.swa_trim"] = dict(window=2048,prefix=int(m[1]))
            continue
        m = ANCHOR.fullmatch(s)
        if m:
            rows, projected = map(int,m.groups())
            if projected == rows-1:
                counts["dflash.anchor_skipped"] += 1
                last_shapes["dflash.anchor_skipped"] = dict(rows=rows, projected=projected)
                continue
        m = DFLASH_CAP.fullmatch(s)
        if m:
            cap, max_cap, probe = map(int,m.groups()[:3])
            if cap <= max_cap:
                dflash_caps += 1
                counts[f"dflash.adaptive_cap{cap}"] += 1
                records.append({"kind":"dflash_cap","cap":cap,"max":max_cap,"probe":probe,
                                "tok_ms":list(map(float,m.groups()[3:10])),
                                "samples":list(map(int,m.groups()[10:17])), "step":int(m[18])})
                continue
        m = WIDTH.fullmatch(s)
        if m:
            configured, requested, actual = map(int,m.groups())
            if actual == requested < configured:
                counts["dflash.short_block"] += 1
                widths.add((configured,requested,actual))
                last_shapes["dflash.short_block"] = dict(configured=configured,requested=requested,actual=actual)
                continue
        m = RESET.fullmatch(s)
        if m:
            ctx, band, sampled = map(int, m.groups())
            resets += 1
            counts["adaptive.reset"] += 1
            records.append({"kind": "reset", "ctx": ctx, "band": band, "sampled": sampled})
            continue
        m = CAP.fullmatch(s)
        if m:
            cap, max_cap, probe = map(int, m.groups()[:3])
            if cap > max_cap:
                ignored_markers += 1
                continue
            caps += 1
            counts[f"adaptive.cap{cap}"] += 1
            records.append({"kind": "cap", "cap": cap, "max": max_cap, "probe": probe,
                            "tok_ms": list(map(float, m.groups()[3:7])),
                            "samples": list(map(int, m.groups()[7:11])), "step": int(m[12])})
            continue
        m = COPY.fullmatch(s)
        if m:
            counts["mtp.history_copy_skipped"] += 1
            last_shapes["mtp.history_copy_skipped"] = {"ctx": int(m[1])}
            continue
        m = SHARE.fullmatch(s)
        if m:
            area, layer, capture, batch, idx_cells = m.groups()
            key = "graph." + area
            counts[key] += 1
            last_shapes[key] = {"layer": int(layer), "batch": int(batch), "idx_cells": int(idx_cells)}
            if capture is not None:
                last_shapes[key]["capture"] = int(capture)
            continue
        m = GRAPH.fullmatch(s)
        if m:
            area, layer, route, batch = m.groups()
            key = f"graph.{area}.{route}"
            counts[key] += 1
            fields = {k:int(v) for k,v in NUMBER.findall(s) if k in GRAPH_FIELDS}
            last_shapes[key] = {"layer":int(layer), "batch":int(batch), **fields}
            continue
        m = BACKEND.fullmatch(s)
        if m:
            route, device, sample = m.groups()
            key = f"backend.fattn.{route}"
            counts[key] += 1
            fields = {k:int(v) for k,v in NUMBER.findall(s) if k in BACKEND_FIELDS}
            last_shapes[key] = {"device":int(device), "sample":int(sample), **fields}
            continue
        ignored_markers += 1
    qsa_work=[estimate_qsa_work(row["blocks"],row["queries"]) for key,row in sorted(last_shapes.items())
              if re.fullmatch(r"qsa\.pair\.[1-4]",key)]
    try:
        direct_report=direct_scan.summary()
    except ValueError:
        counts["q8.direct_scan_invalid"]+=1
        ignored_markers+=1
        direct_report=None
    if counts.get("q8.direct_scan_invalid"):
        direct_report=dict(schema=1,state="INVALID_OBSERVATION",cells=[],
            physical_gpu="NOT_ESTABLISHED",timing_gain="NOT_ESTABLISHED")
    else:
        for field,key in (("launched_geometries","q8.direct_scan.launch"),
                          ("output_checked_geometries","q8.direct_scan.check_output"),
                          ("planner_checked_geometries","q8.direct_scan.check_planner")):
            if direct_report[field]:counts[key]=direct_report[field]
    try:
        rank_report=rank_native.summary()
    except ValueError:
        counts["qsa.rank_native_invalid"]+=1
        ignored_markers+=1
        rank_report=None
    if counts.get("qsa.rank_native_invalid"):
        rank_report=dict(schema=1,state="INVALID_OBSERVATION",cells=[],
            physical_gpu="NOT_ESTABLISHED",timing_gain="NOT_ESTABLISHED")
    else:
        for field,key in (("launched_bands_widths","qsa.rank_native.launch"),
                          ("checked_bands_widths","qsa.rank_native.check")):
            if rank_report[field]:counts[key]=rank_report[field]
    try:
        gdn_report=gdn_alpha.summary()
    except ValueError:
        counts["gdn.alpha_native_invalid"]+=1
        ignored_markers+=1
        gdn_report=None
    if counts.get("gdn.alpha_native_invalid"):
        gdn_report=dict(schema=1,state="INVALID_OBSERVATION",cells=[],
            physical_gpu="NOT_ESTABLISHED",timing_gain="NOT_ESTABLISHED")
    else:
        for field,key in (("launched_geometries","gdn.alpha_native.launch"),
                          ("checked_geometries","gdn.alpha_native.check"),
                          ("dt_registered_geometries","gdn.alpha_native.dt_registration")):
            if gdn_report[field]:counts[key]=gdn_report[field]
    try:
        hc_report=hc_late_tail.summary()
    except ValueError:
        counts["hc.late_tail_native_invalid"]+=1
        ignored_markers+=1
        hc_report=None
    if counts.get("hc.late_tail_native_invalid"):
        hc_report=dict(schema=1,state="INVALID_OBSERVATION",cells=[],dependency_cells=[],
            physical_gpu="NOT_ESTABLISHED",timing_gain="NOT_ESTABLISHED")
    else:
        for field,key in (("launched_geometries","hc.late_tail_native.launch"),
                          ("checked_geometries","hc.late_tail_native.check"),
                          ("registered_geometries","hc.late_tail_native.dep_registration")):
            if hc_report[field]:counts[key]=hc_report[field]
    fabric_report=fabric_alloc.summary()
    if counts.get("fabric.alloc_invalid"):
        fabric_report=dict(schema=1,state="INVALID_OBSERVATION",cells=[],
            physical_residency="NOT_ESTABLISHED",physical_gpu="NOT_ESTABLISHED",bandwidth="NOT_ESTABLISHED")
    elif fabric_report["observed_route_bands"]:
        counts["fabric.alloc.observation"]=fabric_report["observed_route_bands"]
    test19_report=test19.summary(counts)
    fresh_report=fresh.summary(bool(test19_report["marker_counts"]))
    earlier=bool(fresh_report["marker_counts"] or test19_report["marker_counts"])
    result26=t26.summary(earlier or bool(t21.n or t22.n or t23.n or t24.n or t25.n))
    result25=t25.summary(earlier or bool(t26.n or t21.n or t22.n or t23.n or t24.n))
    result24=t24.summary(earlier or bool(t26.n or t25.n or t21.n or t22.n or t23.n))
    result23=t23.summary(earlier or bool(t26.n or t25.n or t21.n or t22.n or t24.n))
    result21=t21.summary(earlier or bool(t26.n or t25.n or t22.n or t23.n or t24.n))
    result22=t22.summary(earlier or bool(t26.n or t25.n or result21["observations"] or t23.n or t24.n))
    if result26["observations"]:counts["test26.research_observations"]=result26["observations"]
    if result25["observations"]:counts["test25.research_observations"]=result25["observations"]
    if result24["observations"]:counts["test24.research_observations"]=result24["observations"]
    if result23["observations"]:counts["test23.research_observations"]=result23["observations"]
    if result22["observations"]:counts["test22.research_observations"]=result22["observations"]
    if result26["issues"]:counts["test26.research_invalid"]=1
    if result25["issues"]:counts["test25.research_invalid"]=1
    if result24["issues"]:counts["test24.research_invalid"]=1
    if result23["issues"]:counts["test23.research_invalid"]=1
    if result22["issues"]:counts["test22.research_invalid"]=1
    if result21["observations"]:counts["test21.research_observations"]=result21["observations"]
    if result21["issues"]:counts["test21.research_invalid"]=1
    if fresh_report["marker_counts"]:
        counts["test20.research_observations"]=sum(fresh_report["marker_counts"].values())
    if fresh_report["issues"]:counts["test20.research_invalid"]=1
    if test19_report["marker_counts"]:
        counts["test19.research_observations"]=sum(test19_report["marker_counts"].values())
    if test19_report["issues"]:counts["test19.research_invalid"]=1
    return {"schema":1, "adaptive_observed":resets > 0 and caps > 0,
            "dflash2_mixed_observed":dflash2_mixed,
            "qsa_scoped_observed":qsa_scoped,
            "dflash_adaptive_observed":dflash2_mixed and resets > 0 and dflash_caps > 0,
            "dflash_short_widths":[list(w) for w in sorted(widths)],
            "marker_counts":dict(sorted(counts.items())), "last_shapes":last_shapes,
            "recent_adaptive":list(records), "dual_cycle_samples":dual_cycles.summary(), "qsa_last_pair_shapes_all_visible_hypothesis":qsa_work, "runtime":runtime.summary(), "triage":triage.summary(), "gpu_timeline":timeline.summary(), "direct_scan":direct_report, "qsa_rank_native":rank_report, "gdn_alpha_native":gdn_report, "hc_late_tail_native":hc_report, "fabric_alloc":fabric_report, "test19":test19_report, "test20":fresh_report, "test21":result21, "test22":result22, "test23":result23, "test24":result24, "test25":result25, "test26":result26, "ignored_markers":ignored_markers,
            "limitations":["Only allowlisted structured markers; no raw lines, paths or prompts.",
                           "Graph/host dispatch markers are not GPU launch counts or timing.",
                           "QSA route samples are bounded by geometry/width. Schema-1 graph/dispatch samples have no role; schema-2 uses fixed graph tags (unknown explicit for untagged dispatch).",
                           "Selection and matcher observations describe reached graph/host routes, not GPU execution counts; absence is not a fallback observation.",
                           "Missing markers may mean disabled tracing, unsupported format or incomplete log.",
                           "Adaptive markers indicate activation, not performance or correctness."]}


def require_feature_evidence(support, mode, phase, expected_family=1):
    """Use one validator in runner and comparison; never infer activation from flags."""
    if support.get("schema") != 1:
        raise ValueError("unsupported support evidence")
    counts = support.get("marker_counts", {})
    if any(v and k.startswith("test26.") for k,v in counts.items()):
        raise ValueError("Test26 diagnostic evidence is outside qualified production phases")
    if any(v and k.startswith("test25.") for k,v in counts.items()):
        raise ValueError("Test25 diagnostic evidence is outside qualified production phases")
    if any(v and k.startswith("test24.") for k,v in counts.items()):
        raise ValueError("Test24 diagnostic evidence is outside qualified production phases")
    if any(v and k.startswith("test23.") for k,v in counts.items()):
        raise ValueError("Test23 diagnostic evidence is outside qualified production phases")
    if any(v and k.startswith("test22.") for k,v in counts.items()):
        raise ValueError("Test22 diagnostic evidence is outside qualified production phases")
    if any(v and k.startswith("test21.") for k,v in counts.items()):
        raise ValueError("Test21 diagnostic evidence is outside qualified production phases")
    if any(v and k.startswith("test20.") for k,v in counts.items()):
        raise ValueError("Test20 diagnostic evidence is outside qualified production phases")
    if any(v and k.startswith("test19.") for k,v in counts.items()):
        raise ValueError("Test19 diagnostic evidence is outside qualified production phases")
    if counts.get("kernel.parity_failure"):
        raise ValueError("native kernel parity failure observed")
    if counts.get("perf.auto_invalid"):
        raise ValueError("malformed automatic profile marker")
    if any(v and k.startswith("q8.direct_scan") for k,v in counts.items()):
        raise ValueError("direct-scan research evidence is outside qualified production phases")
    if any(v and k.startswith("fabric.alloc") for k,v in counts.items()):
        raise ValueError("Fabric allocation research evidence is outside qualified production phases")
    if any(v and k.startswith("hc.late_tail_native") for k,v in counts.items()):
        raise ValueError("HC late tail research evidence is outside qualified production phases")
    if any(v and k.startswith("gdn.alpha_native") for k,v in counts.items()):
        raise ValueError("GDN alpha research evidence is outside qualified production phases")
    if any(v and k.startswith("qsa.rank_native") for k,v in counts.items()):
        raise ValueError("QSA rank research evidence is outside qualified production phases")
    tk={k.rsplit(".",1)[1] for k,v in counts.items() if k.startswith("topk.tie_dispatch.") and v}
    tc={k.rsplit(".",1)[1] for k,v in counts.items() if k.startswith("topk.tie_check.") and v}
    ta={k.rsplit(".",1)[1] for k,v in counts.items() if k.startswith("topk.tie_check.1.") and v}
    if phase in TOPK_PHASES:
        if counts.get("runtime.invalid") or not tk or expected_family not in (1,2) or mode==DUAL_MODE:
            raise ValueError("isolated top-k candidate dispatch not established")
        if phase.endswith("-check"):
            if tc!=tk or not ta:
                raise ValueError("exact index parity and at least one actual parallel tie gather required")
        elif tc:
            raise ValueError("top-k parity diagnostic contaminates timing")
    elif tk or tc:
        raise ValueError("unexpected top-k candidate dispatch")
    kernel_required = {
        "q8-compact-moe": ("q8.compact_moe",),
        "q8-expert-reuse": ("q8.reuse.unfused",),
        "q8-expert-fused": ("q8.reuse.fused",),
        "qsa-direct-prefill": ("qsa.direct_prefill",),
        "q8-expert-reuse-check": ("q8.reuse.unfused", "q8.check.unfused"),
        "q8-expert-fused-check": ("q8.reuse.fused", "q8.check.fused"),
        "qsa-direct-prefill-check": ("qsa.direct_prefill", "qsa.direct_check"),
        "qsa-wave32-decode": ("qsa.wave32_decode",),
        "qsa-wave32-decode-check": ("qsa.wave32_decode", "qsa.wave32_check"),
    }
    for key in kernel_required.get(phase, ()):
        if type(counts.get(key)) is not int or counts[key] < 1:
            raise ValueError("required native kernel evidence not observed: " + key)
    ple_required = {
        "ple-io-pool": ("ple.io_reuse",),
        "ple-tail": ("ple.tail_reuse",),
        "ple-hash-prefix": ("ple.hash.input", "ple.hash.prefetch"),
        "ple-combined": ("ple.io_reuse", "ple.tail_reuse", "ple.hash.input", "ple.hash.prefetch"),
        "ple-small-direct": ("ple.small.direct",),
        "ple-gather-scratch": ("ple.small.scratch",),
        "ple-small-combined": ("ple.small.direct","ple.small.scratch"),
        "ple-all": ("ple.io_reuse","ple.tail_reuse","ple.hash.input","ple.hash.prefetch",
                    "ple.small.direct","ple.small.scratch"),
    }
    auto = phase in AUTO_PROFILE_PHASES
    auto_moe = phase in AUTO_MOE_PHASES
    auto_runtime=phase in AUTO_RUNTIME_PHASES
    auto_pair=phase in AUTO_PAIR_PHASES
    auto_integer=phase in AUTO_INTEGER_PHASES
    auto_lowbit=phase in AUTO_LOWBIT_PHASES
    auto_check = auto and phase.endswith("-check")
    tail_phase=phase in TAIL_PHASES
    scan_exec={k.removeprefix("moe.scan.") for k,v in counts.items() if k.startswith("moe.scan.") and v}
    scan_checks={k.removeprefix("moe.scan_check.") for k,v in counts.items() if k.startswith("moe.scan_check.") and v}
    flash_compact=any(k.startswith("flash.compact.") and v for k,v in counts.items())
    scan_phase=tail_phase or phase in ("q8-compact-scan","q8-compact-scan-check","flash-compact-scan","flash-compact-scan-check")
    flash_phase=phase.startswith("flash-compact-")
    if phase in COMPACT_TILE_PHASES:
        prefix, _, width = phase.split("-")
        wanted = f"compact.tile.{prefix}.{int(width[1:])}"
        actual = {k for k,v in counts.items() if k.startswith("compact.tile.") and v}
        if mode!="off" or expected_family!=(2 if prefix=="flash" else 1) or actual!={wanted}:
            raise ValueError("compact tile sweep lacks exact observed width/family evidence")
    if flash_phase and (expected_family!=2 or mode!="off" or not flash_compact):
        raise ValueError("actual Flash-Next compact GGUF path not observed")
    if flash_compact and (expected_family!=2 or not (auto or flash_phase)):
        raise ValueError("unexpected Flash-Next compact path")
    if scan_exec and (not (auto or scan_phase) or any(
            x.split(".")[0]!=("512" if expected_family==2 else "256") for x in scan_exec)):
        raise ValueError("unexpected descriptor scan geometry or phase")
    if scan_phase and (not scan_exec or (expected_family==1 and not counts.get("q8.compact_moe"))):
        raise ValueError("actual compact descriptor scan not observed")
    if scan_checks and not (auto_check or (scan_phase and phase.endswith("-check"))):
        raise ValueError("descriptor check contaminates throughput")
    if (auto_check or (scan_phase and phase.endswith("-check"))) and scan_exec!=scan_checks:
        raise ValueError("descriptor scan/check shape mismatch")
    tail_exec={k.removeprefix("runtime.tail.") for k,v in counts.items() if k.startswith("runtime.tail.") and v}
    tail_checks={k.removeprefix("runtime.tail_check.") for k,v in counts.items() if k.startswith("runtime.tail_check.") and v}
    if (tail_exec or tail_checks) and not (auto_runtime or tail_phase):
        raise ValueError("unexpected descriptor tail path")
    if not tail_exec<=scan_exec:
        raise ValueError("tail path missing matching grouped scan")
    if tail_phase and not tail_exec:
        raise ValueError("actual large-prefill tail initialization not observed")
    if auto_check or (tail_phase and phase.endswith("-check")):
        if tail_exec!=tail_checks or not tail_checks<=scan_checks:
            raise ValueError("tail descriptor check evidence differs")
    elif tail_checks:
        raise ValueError("tail parity instrumentation contaminates timing")
    pair_exec={k.removeprefix("qsa.pair.") for k,v in counts.items() if k.startswith("qsa.pair.") and v}
    pair_checks={k.removeprefix("qsa.pair_check.") for k,v in counts.items() if k.startswith("qsa.pair_check.") and v}
    pair_defaults=support.get("last_shapes",{}).get("qsa.pair_default",{})
    pair_phase=phase in PAIR_PHASES
    if auto_pair or pair_phase:
        if counts.get("runtime.invalid") or counts.get("qsa.pair_default")!=1:
            raise ValueError("exact paired QSA default marker required")
        if pair_defaults!=dict(family=expected_family if auto_pair else 0,enabled=1):
            raise ValueError("paired QSA default differs")
        if pair_phase and (not pair_exec or counts.get("qsa.direct_prefill")):
            raise ValueError("isolated paired QSA decode not observed or prefill path contaminated")
        if pair_exec and not counts.get("qsa.wave32_decode"):
            raise ValueError("paired path missing parent wave32 evidence")
        if auto_check or (pair_phase and phase.endswith("-check")):
            if pair_exec!=pair_checks or (pair_checks and not counts.get("qsa.wave32_check")):
                raise ValueError("paired decode/check widths differ")
        elif pair_checks or (pair_phase and counts.get("qsa.wave32_check")):
            raise ValueError("paired parity instrumentation contaminates timing")
    elif pair_exec or pair_checks or pair_defaults.get("enabled") or (auto and counts.get("qsa.pair_default")):
        raise ValueError("unexpected paired QSA optimization; use Test13 phase")
    dpp_exec={k.removeprefix("qsa.dpp.") for k,v in counts.items() if k.startswith("qsa.dpp.") and v}
    dpp_checks={k.removeprefix("qsa.dpp_check.") for k,v in counts.items() if k.startswith("qsa.dpp_check.") and v}
    flash_q8_exec={k.removeprefix("flash.q8_reuse.") for k,v in counts.items() if k.startswith("flash.q8_reuse.") and v}
    flash_q8_checks={k.removeprefix("flash.q8_check.") for k,v in counts.items() if k.startswith("flash.q8_check.") and v}
    dpp_def=support.get("last_shapes",{}).get("qsa.dpp_default",{})
    flash_q8_def=support.get("last_shapes",{}).get("flash.q8_default",{})
    dpp_phase=phase in DPP_PHASES
    flash_q8_phase=phase in FLASH_Q8_PHASES
    if phase in TEST14_PHASES:
        if counts.get("runtime.invalid") or counts.get("qsa.dpp_default")!=1 or counts.get("flash.q8_default")!=1:
            raise ValueError("exact Test14 integer-path default markers required")
        family=expected_family if auto_integer else 0
        if dpp_def!=dict(family=family,enabled=int(auto_integer or dpp_phase)) or flash_q8_def!=dict(
                family=family,enabled=int((auto_integer and expected_family==2) or flash_q8_phase)):
            raise ValueError("Test14 integer-path defaults differ")
        if dpp_phase and (not dpp_exec or counts.get("qsa.direct_prefill")):
            raise ValueError("isolated QSA DPP path not observed")
        if dpp_exec and (not (auto_integer or dpp_phase) or not counts.get("qsa.wave32_decode")):
            raise ValueError("unexpected DPP path or missing parent wave32 evidence")
        if any(k.startswith("1.") and k.split(".")[1] not in pair_exec for k in dpp_exec):
            raise ValueError("DPP paired width has no matching pair marker")
        if dpp_phase and not pair_phase and any(k.startswith("1.") for k in dpp_exec):
            raise ValueError("paired DPP contaminates single-key experiment")
        if dpp_phase and pair_phase and not any(k.startswith("1.") for k in dpp_exec):
            raise ValueError("paired DPP not observed")
        if flash_q8_phase and (expected_family!=2 or mode!="off" or not flash_q8_exec):
            raise ValueError("actual Flash-Next Q8 reuse path required")
        if flash_q8_exec and (expected_family!=2 or not (auto_integer or flash_q8_phase)):
            raise ValueError("unexpected Flash-Next Q8 reuse path")
        check14=auto_check or (dpp_phase or flash_q8_phase) and phase.endswith("-check")
        if check14:
            if dpp_exec!=dpp_checks or flash_q8_exec!=flash_q8_checks or (dpp_checks and not counts.get("qsa.wave32_check")):
                raise ValueError("Test14 per-shape execution/check evidence differs")
        elif dpp_checks or flash_q8_checks or (dpp_phase and counts.get("qsa.wave32_check")):
            raise ValueError("Test14 parity diagnostics contaminate throughput")
    elif dpp_exec or dpp_checks or flash_q8_exec or flash_q8_checks or dpp_def.get("enabled") or flash_q8_def.get("enabled") or (auto and (dpp_def or flash_q8_def)):
        raise ValueError("unexpected Test14 integer path; use its own phase")
    lowbit_exec={k.removeprefix("flash.lowbit_reuse.") for k,v in counts.items() if k.startswith("flash.lowbit_reuse.") and v}
    lowbit_checks={k.removeprefix("flash.lowbit_check.") for k,v in counts.items() if k.startswith("flash.lowbit_check.") and v}
    lowbit_def=support.get("last_shapes",{}).get("flash.lowbit_default",{})
    lowbit_phase=phase in FLASH_LOWBIT_PHASES
    if phase in TEST15_PHASES:
        if counts.get("runtime.invalid") or counts.get("flash.lowbit_default")!=1:
            raise ValueError("exact Test15 lowbit default marker required")
        if lowbit_def!=dict(family=expected_family if auto_lowbit else 0,
                            enabled=int((auto_lowbit and expected_family==2) or lowbit_phase)):
            raise ValueError("Test15 lowbit defaults differ")
        if lowbit_phase and (expected_family!=2 or mode!="off" or not lowbit_exec):
            raise ValueError("actual Flash-Next lowbit reuse path required")
        if lowbit_exec and (expected_family!=2 or not (auto_lowbit or lowbit_phase)):
            raise ValueError("unexpected Flash-Next lowbit reuse path")
        if auto_check or (lowbit_phase and phase.endswith("-check")):
            if lowbit_exec!=lowbit_checks:
                raise ValueError("Test15 per-kind/shape execution/check evidence differs")
        elif lowbit_checks:
            raise ValueError("Test15 parity diagnostics contaminate throughput")
    elif lowbit_exec or lowbit_checks or lowbit_def.get("enabled") or (auto and lowbit_def):
        raise ValueError("unexpected Test15 lowbit path; use its own phase")
    runtime_defaults=support.get("last_shapes",{}).get("runtime.defaults",{})
    if phase in TEST12_PHASES:
        if counts.get("runtime.invalid") or counts.get("runtime.defaults")!=1:
            raise ValueError("exact Test12 runtime defaults evidence required")
        expected=dict(family=expected_family if auto_runtime else 0,
                      skip_clone=int(auto_runtime or phase=="sampler-clone-skip"),
                      tail_init=int(auto_runtime or tail_phase),log=1)
        if runtime_defaults!=expected or not counts.get("runtime.request"):
            raise ValueError("runtime defaults or actual final request evidence differs")
        if auto_runtime or phase=="sampler-clone-skip":
            if mode==DUAL_MODE:
                raise ValueError("use isolated dual experiment, not pure profile qualification")
            kind=0 if mode=="off" else 2 if mode in DFLASH_MODES else 1
            if (counts.get("runtime.normalized",0)!=int(kind!=0) or
                    (kind and support.get("last_shapes",{}).get("runtime.normalized")!={"kind":kind})):
                raise ValueError("actual local speculative CLI normalization not observed")
        if phase=="sampler-clone-skip" and (mode=="off" or not support.get("runtime",{}).get("final_event_totals",{}).get("clone_skipped")):
            raise ValueError("actual sampler clone avoidance not observed")
    elif auto and counts.get("runtime.defaults"):
        raise ValueError("use auto-profile-runtime for Test12, not an earlier profile phase")
    elif runtime_defaults and (runtime_defaults.get("skip_clone") or runtime_defaults.get("tail_init")):
        raise ValueError("unexpected Test12 optimization enabled in isolated phase")
    if counts.get("moe.defaults_invalid"):
        raise ValueError("malformed MoE defaults evidence")
    if auto_moe and counts.get("moe.defaults")!=1:
        raise ValueError("exact Test11 MoE defaults marker required")
    if auto and not auto_moe and (counts.get("moe.defaults") or flash_compact or scan_exec or scan_checks):
        raise ValueError("use auto-profile-moe for the Test11 profile, not the historical Test10 phase")
    if counts.get("moe.defaults"):
        defaults=support.get("last_shapes",{}).get("moe.defaults",{})
        if counts["moe.defaults"]!=1:
            raise ValueError("ambiguous MoE defaults")
        if auto and defaults!=dict(family=expected_family,compact=int(expected_family==2),scan=1):
            raise ValueError("automatic MoE defaults not observed")
        if not auto and (defaults.get("family")!=0 or defaults.get("compact")!=int(flash_phase) or
                         defaults.get("scan")!=int(scan_phase)):
            raise ValueError("isolated MoE controls differ")
    if auto:
        marker=support.get("last_shapes",{}).get("perf.auto",{})
        if counts.get("perf.auto")!=1 or marker.get("family") != expected_family or marker.get("master") not in (-1,1):
            raise ValueError("actual recognized automatic profile not observed")
        if auto_runtime and expected_family==1:
            if marker.get("mtp")!=int(mode!="off" and mode not in DFLASH_MODES) or marker.get("dflash")!=int(mode in DFLASH_MODES):
                raise ValueError("selected pure drafter profile was not admitted")
        if marker.get("requested")!=marker.get("effective"):
            raise ValueError("profile defaults not all effective; use isolated phase for overrides")
        if expected_family==2 and (mode!="off" or any(k.startswith("q8.") and v for k,v in counts.items())):
            raise ValueError("Flash-Next automatic profile only qualifies AR in this client")
        pairs={
            "q8.reuse.unfused":"q8.check.unfused",
            "q8.reuse.fused":"q8.check.fused",
            "q8.reuse.shared":"q8.check.shared",
            "qsa.direct_prefill":"qsa.direct_check",
            "qsa.wave32_decode":"qsa.wave32_check",
        }
        narrow_exec={k.removeprefix("q8.narrow.") for k,v in counts.items() if k.startswith("q8.narrow.") and v}
        narrow_parity={k.removeprefix("q8.narrow_check.") for k,v in counts.items() if k.startswith("q8.narrow_check.") and v}
        checks=any(counts.get(k) for k in pairs.values()) or bool(narrow_parity) or bool(scan_checks) or bool(flash_q8_checks) or bool(dpp_checks) or bool(lowbit_checks)
        if auto_check:
            if not checks:
                raise ValueError("no actual GPU bitwise check observed in combined profile")
            for execution,parity in pairs.items():
                if bool(counts.get(execution))!=bool(counts.get(parity)):
                    raise ValueError("missing or unpaired combined profile check: "+execution)
            if narrow_exec!=narrow_parity:
                raise ValueError("combined profile narrow capacity parity evidence mismatch")
        elif checks:
            raise ValueError("parity instrumentation observed in automatic profile timing")
        if not (flash_compact or scan_exec or flash_q8_exec or dpp_exec or lowbit_exec) and not any(counts.get(k) for k in ("ple.io_reuse","ple.tail_reuse","ple.hash.input","ple.hash.prefetch",
                                          "ple.small.direct","ple.small.scratch","qsa.direct_prefill",
                                          "qsa.wave32_decode","q8.compact_moe","q8.reuse.unfused","q8.reuse.fused")):
            raise ValueError("no actual automatic fast-path execution observed")
    elif counts.get("perf.auto") and support.get("last_shapes",{}).get("perf.auto",{}).get("requested"):
        raise ValueError("automatic defaults contaminate isolated phase")
    required_ple=ple_required.get(phase,())
    for key in required_ple:
        if type(counts.get(key)) is not int or counts[key] < 1:
            raise ValueError("required actual PLE evidence not observed: " + key)
    for key in set(ple_required["ple-all"])-set(required_ple):
        if not auto and counts.get(key):
            raise ValueError("unexpected additional PLE path: " + key)
    narrow_phases = ("q8-expert-narrow", "q8-expert-narrow-fused",
                     "q8-expert-narrow-check", "q8-expert-narrow-fused-check")
    narrow = {k.removeprefix("q8.narrow.") for k,v in counts.items() if k.startswith("q8.narrow.") and v}
    narrow_checks = {k.removeprefix("q8.narrow_check.") for k,v in counts.items() if k.startswith("q8.narrow_check.") and v}
    if phase in narrow_phases:
        fused_phase = "-fused" in phase
        wanted = ("fused","shared") if fused_phase else ("unfused",)
        if not any(k.split(".")[-1] in wanted for k in narrow):
            raise ValueError("required narrow Q8 execution not observed")
        if not counts.get("q8.reuse.fused" if fused_phase else "q8.reuse.unfused"):
            raise ValueError("required original Q8 reuse dispatch not observed")
        if not fused_phase and (counts.get("q8.reuse.fused") or any(k.split(".")[-1] != "unfused" for k in narrow)):
            raise ValueError("unexpected fused path in unfused experiment")
        if phase.endswith("-check"):
            if not counts.get("q8.check.fused" if fused_phase else "q8.check.unfused") or narrow != narrow_checks:
                raise ValueError("each observed narrow capacity/fusion must have bitwise check evidence")
        elif narrow_checks or any(counts.get(k) for k in ("q8.check.fused","q8.check.unfused","q8.check.shared","qsa.direct_check","qsa.wave32_check")):
            raise ValueError("parity instrumentation observed in throughput experiment")
    elif not auto and (narrow or narrow_checks):
        raise ValueError("unexpected narrow Q8 path in isolated experiment")
    if phase in ("q8-expert-reuse", "q8-expert-reuse-check") and counts.get("q8.reuse.fused"):
        raise ValueError("unexpected fused path in unfused experiment")
    if phase in ("q8-expert-reuse", "q8-expert-fused", "qsa-direct-prefill", "q8-compact-moe", "qsa-wave32-decode") and any(
            counts.get(k) for k in ("q8.check.fused", "q8.check.unfused", "q8.check.shared", "qsa.direct_check", "qsa.wave32_check")):
        raise ValueError("parity instrumentation observed in throughput experiment")
    if phase in ("qsa-wave32-decode", "qsa-wave32-decode-check") and counts.get("qsa.direct_prefill"):
        raise ValueError("unexpected prefill scorer in isolated decode experiment")
    if mode == DUAL_MODE:
        if support.get("dflash2_mixed_observed") is not True or not all(counts.get(k) for k in (
                "dual.ready", "dual.owner0", "dual.owner1.proposed", "dual.owner2.proposed")):
            raise ValueError("both committed dual proposal owners and AR control not observed")
        if phase in ("dual-swa-trim", "dual-combined") and not counts.get("dflash.swa_trim"):
            raise ValueError("snapshot-free DFlash2 rewind not observed")
        if phase in ("dual-ring-prefill", "dual-combined") and not counts.get("dflash.ring_prefill"):
            raise ValueError("DFlash2 cold ring prefill not observed")
        if phase == "dual-combined" and not all(counts.get(k) for k in (
                "dflash.feature_batch", "dflash.anchor_skipped", "dflash.short_block")):
            raise ValueError("not all combined dual fast paths observed")
    if mode in DFLASH_MODES and support.get("dflash2_mixed_observed") is not True:
        raise ValueError("DFlash2 mixed feature activation not observed")
    if mode == "adaptive" and support.get("adaptive_observed") is not True:
        raise ValueError("MTP adaptive scheduler not observed")
    if mode == "dflashadaptive" and support.get("dflash_adaptive_observed") is not True:
        raise ValueError("DFlash2 adaptive scheduler not observed")
    if phase == "dflash-feature-batch" and not counts.get("dflash.feature_batch"):
        raise ValueError("DFlash2 batched feature access not observed")
    if phase in ("dflash-no-anchor", "dflash-combined") and not counts.get("dflash.anchor_skipped"):
        raise ValueError("DFlash2 compact anchor projection not observed")
    if phase in ("dflash-short-block", "dflash-combined"):
        widths = support.get("dflash_short_widths", [])
        if mode in DFLASH_SPLIT:
            cap = int(verify_limit(mode))
            if [7,cap,cap] not in widths:
                raise ValueError("requested reduced DFlash2 width not observed")
        elif mode != "dflashadaptive" or not any(len(w)==3 and w[0]==7 and w[1]==w[2] and 1<=w[2]<7 for w in widths):
            raise ValueError("DFlash2 adaptive short block not observed")
    if phase == "mtp-scoped-profile" and support.get("qsa_scoped_observed") is not True:
        raise ValueError("model-scoped QSA/IndexShare decisions not observed")
    if phase == "mtp-no-history-copy" and not counts.get("mtp.history_copy_skipped"):
        raise ValueError("MTP history-copy fast path not observed")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--log", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    from log_input import summarize_file
    report = summarize_file(a.log,summarize)
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main()
