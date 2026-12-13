"""Bounded Test19 selection and research markers; no private text or GPU claims."""
import collections,math,re
PROFILES={
    "reference":False,"reference-graphs-off":True,"direct-scan":False,"direct-scan-check":True,
    "late-tail":False,"gdn-alpha":False,"qsa-rank":False,"qsa-rank-check":True,"qsa-rank-order":False,
    "qsa-pool-views":False,"vision-history":False,"mtp-defer":False,"mtp-mask-tile":False,
    "mtp-mask-tile-check":True,"mtp-gather":True,"mtp-gather-check":True,"mtp-margin":False,
    "vision-adapt":False,"qsa-wide-pair":False,"qsa-wide-pair-check":True,"cache-rearm":False}
PROFILE=re.compile(r"Q4R_TEST19_PROFILE schema=1 selected=([a-z-]{1,32}) graphs_off=([01])")
UINT=r"([0-9]{1,9})"
FLOAT=r"([0-9]{1,12}(?:\.[0-9]{1,12})?(?:e[+-]?[0-9]{1,3})?)"
def rx(x):return re.compile(x.replace("@",UINT).replace("~",FLOAT))
PATTERNS={
    "Q4R_MTP2_RESEARCH":("mtp2_admission",rx(r"Q4R_MTP2_RESEARCH schema=1 defer_hrow=([01]) margin_cap=([01])"),("defer_hrow","margin_cap")),
    "Q4R_MTP2_MARGIN_STOP":("margin_stop",rx(r"Q4R_MTP2_MARGIN_STOP schema=1 active=1"),()),
    "Q4R_QSA_RANK_ORDER":("rank_order",rx(r"Q4R_QSA_RANK_ORDER schema=1 bypass=1 cells=@"),("cells",)),
    "Q4R_QSA_POOL_VIEWS":("pool_views",rx(r"Q4R_QSA_POOL_VIEWS schema=1 graph=1 blocks=@ dim=@ ratio=4"),("blocks","dim")),
    "Q4R_VISION_ADAPT":("vision_admission",rx(r"Q4R_VISION_ADAPT schema=1 eligible=([01]) greedy_only=1 history=([01])"),("eligible","history")),
    "Q4R_VISION_HISTORY":("history_admission",rx(r"Q4R_VISION_HISTORY schema=1 eligible=([01]) pure_mtp=([01])"),("eligible","pure_mtp")),
    "Q4R_VISION_HISTORY_COPY":("history_skip",rx(r"Q4R_VISION_HISTORY_COPY schema=1 skipped=1 ctx=@"),("ctx",)),
    "Q4R_MTP_MASK_TILE":("mask_tile",rx(r"Q4R_MTP_MASK_TILE schema=1 active=1 cells=@ rows=@ picks=@"),("cells","rows","picks")),
    "Q4R_MTP_MASK_TILE_CHECK":("mask_tile_check",rx(r"Q4R_MTP_MASK_TILE_CHECK schema=1 pass=1 cells=@ rows=@ picks=@ bytes=@"),("cells","rows","picks","bytes")),
    "Q4R_MTP_SHARE_GATHER":("gather",rx(r"Q4R_MTP_SHARE_GATHER schema=1 active=1 cells=@ picks=@ padded=@ host_status_sync=1"),("cells","picks","padded")),
    "Q4R_MTP_SHARE_GATHER_CHECK":("gather_check",rx(r"Q4R_MTP_SHARE_GATHER_CHECK schema=1 pass=1 max_abs=~ max_scaled=~"),("max_abs","max_scaled")),
    "Q4R_QSA_CACHE_REARM":("cache_rearm",rx(r"Q4R_QSA_CACHE_REARM schema=1 active=1 cells=@ full_rebuild=1"),("cells",)),
    "Q4R_RANKED_SHADOW":("ranked_shadow",rx(r"Q4R_RANKED_SHADOW schema=1 submitted=1 ranked=([01]) blocks=@ hypothetical_hits=@ dirty=@ budget=@ full=([01]) physical_gpu=0"),("ranked","blocks","hypothetical_hits","dirty","budget","full"))
}
WIDE=rx(r"Q4R_QSA_PAIR_DECODE active=1 blocks=@ queries=([5-8]) keys_per_wave=2")
WIDE_CHECK=rx(r"Q4R_QSA_PAIR_DECODE_CHECK pass=1 queries=([5-8])")
def valid(k,d):
    if k=="mtp2_admission":return bool(d["defer_hrow"] or d["margin_cap"])
    if k=="history_admission":return d["eligible"]<=d["pure_mtp"]
    if k in ("rank_order","cache_rearm"):return 0<=d["cells"]<=262144 and (k!="rank_order" or d["cells"]>=1)
    if k=="pool_views":return 1<=d["blocks"]<=65536 and 1<=d["dim"]<=8192
    if k=="history_skip":return 1<=d["ctx"]<=262144
    if k in ("mask_tile","mask_tile_check","gather"):
        c,p=d["cells"],d["picks"]
        if not (32768<=c<=262144 and 1<=p<=2304):return False
        if k=="gather":return d["padded"]==((p+255)//256)*256 and 2*d["padded"]<=c
        return 1<=d["rows"]<=8 and (k!="mask_tile_check" or d["bytes"] in (c*d["rows"]*2,c*d["rows"]*4))
    if k=="gather_check":return all(math.isfinite(x) and x>=0 for x in d.values()) and d["max_scaled"]<=0.001
    if k=="wide_pair":return 8192<=d["blocks"]<=65536
    if k=="ranked_shadow":
        return (0<=d["blocks"]<=65536 and d["hypothetical_hits"]+d["dirty"]==d["blocks"]
                and d["budget"]<=65536 and d["full"]==int(d["dirty"]>d["budget"]))
    return True
class Test19Evidence:
    def __init__(self):
        self.profile=None
        self.counts=collections.Counter()
        self.rows=collections.defaultdict(lambda:collections.deque(maxlen=32))
        self.issues=set()
    def consume(self,s):
        token=s.split(" ",1)[0]
        if token=="Q4R_TEST19_PROFILE":
            m=PROFILE.fullmatch(s)
            if not m or m[1] not in PROFILES or PROFILES[m[1]]!=bool(int(m[2])):
                self.issues.add("INVALID_PROFILE_SELECTION")
            elif self.profile is not None:self.issues.add("REPEATED_PROFILE_SELECTION")
            else:self.profile={"name":m[1],"graphs_off":int(m[2])}
            self.counts["selection"]+=1
            return True
        if token=="Q4R_PROFILE_LAUNCHER":
            self.counts["launcher_error"]+=1
            self.issues.add("LAUNCHER_ERROR")
            return True
        if token in PATTERNS:
            k,p,fields=PATTERNS[token];m=p.fullmatch(s)
        elif token=="Q4R_QSA_PAIR_DECODE" and (m:=WIDE.fullmatch(s)):
            k,fields="wide_pair",("blocks","queries")
        elif token=="Q4R_QSA_PAIR_DECODE_CHECK" and (m:=WIDE_CHECK.fullmatch(s)):
            k,fields="wide_pair_check",("queries",)
        else:return False
        if m is None:
            self.issues.add("MALFORMED_RESEARCH_MARKER")
            self.counts["invalid"]+=1
            return True
        try:
            values=[float(v) if k=="gather_check" else int(v) for v in m.groups()]
            row=dict(zip(fields,values))
            if not valid(k,row):raise ValueError("range")
        except (ValueError,OverflowError):
            self.issues.add("INVALID_RESEARCH_GEOMETRY")
            self.counts["invalid"]+=1
            return True
        self.counts[k]+=1
        self.rows[k].append(row)
        return True
    def summary(self,legacy_counts):
        counts=dict(self.counts)
        issues=set(self.issues)
        for check,launch in (("mask_tile_check","mask_tile"),("gather_check","gather"),("wide_pair_check","wide_pair")):
            if counts.get(check) and not counts.get(launch):issues.add("CHECK_WITHOUT_ROUTE_SAMPLE")
        if counts.get("mask_tile_check") and counts.get("mask_tile"):
            a=self.rows["mask_tile_check"][0];b=self.rows["mask_tile"][0]
            if any(a[k]!=b[k] for k in ("cells","rows","picks")):issues.add("MASK_CHECK_SHAPE_DIFFERS")
        direct=legacy_counts.get("q8.direct_scan.launch",0)
        direct_check=min(legacy_counts.get("q8.direct_scan.check_output",0),legacy_counts.get("q8.direct_scan.check_planner",0))
        selection=self.profile["name"] if self.profile else None
        check_seen=any(v for k,v in counts.items() if k.endswith("_check")) or bool(legacy_counts.get("q8.direct_scan.check_output"))
        state="NO_PROFILE_MARKER"
        if selection:
            if selection in ("reference","reference-graphs-off"):
                extra=any(v for k,v in counts.items() if k not in ("selection",)) or any(
                    v for k,v in legacy_counts.items() if k.startswith(("q8.direct_scan.","hc.late_tail_native.","gdn.alpha_native.","qsa.rank_native.","fabric.alloc.")))
                if extra:issues.add("REFERENCE_RESEARCH_MARKER_PRESENT")
                state="REFERENCE_SELECTED_ONLY"
            elif selection in ("direct-scan","direct-scan-check"):
                unrelated=any(v for k,v in counts.items() if k not in ("selection",)) or any(
                    v for k,v in legacy_counts.items() if k.startswith(("hc.late_tail_native.","gdn.alpha_native.","qsa.rank_native.","fabric.alloc.")))
                if unrelated:issues.add("UNEXPECTED_RESEARCH_MARKER")
                if legacy_counts.get("q8.direct_scan_invalid"):issues.add("INVALID_DIRECT_SCAN")
                if selection=="direct-scan" and check_seen:issues.add("CHECK_IN_TIMING_PROFILE")
                state=("DIRECT_SCAN_CHECK_OBSERVED" if selection.endswith("-check") and direct and direct_check==direct
                       else "DIRECT_SCAN_ROUTE_OBSERVED" if direct and selection=="direct-scan"
                       else "SELECTED_WITHOUT_REQUIRED_EVIDENCE")
                if selection.endswith("-check") and direct and direct_check!=direct:issues.add("INCOMPLETE_DIRECT_SCAN_CHECK")
            else:
                # The remaining variants are source allowlisted but not the
                # initial four portable derivatives. Retain observations only.
                state="OTHER_PROFILE_OBSERVATIONS_ONLY"
                if not selection.endswith("-check") and check_seen:issues.add("CHECK_IN_TIMING_PROFILE")
        if issues:state="REVIEW_REQUIRED"
        return dict(schema=1,state=state,selection=self.profile,issues=sorted(issues),
            marker_counts=counts,recent={k:list(v) for k,v in sorted(self.rows.items())},
            direct_scan_geometries=direct,direct_scan_planner_output_checked=direct_check,
            diagnostic_check_observed=bool(check_seen),physical_gpu="NOT_ESTABLISHED",
            controlled_speedup="NOT_ESTABLISHED",quality="NOT_ESTABLISHED",
            limitations=["Selection/admission is not dispatch. Bounded route samples are not a kernel call census.",
                "Check observations do not prove full model parity or GPU timing. Missing markers are not fallback evidence.",
                "Ranked shadow observations are hypothetical and must never be treated as physical cache hits."])
