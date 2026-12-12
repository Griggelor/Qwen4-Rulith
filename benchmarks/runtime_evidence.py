"""Bounded numeric Test12 telemetry, no raw log content or user identifiers."""
import collections
import re
from speculation_observations import SpeculationObservations

N=r"[0-9]{1,16}"
MS=N+r"\.[0-9]{3}"
COMMON=("ctx","cached","pp","gen","drafted","accepted","verifies")
REQUEST=COMMON+("pp_ms","gen_ms","clone_kept","clone_skipped","restores")
PROGRESS=COMMON+("window_tokens","window_us","clone_skipped","restores")
WINDOW=("passes","rows","wall_us","draft_us","decode_us","catchup_us","sample_us","gap_us")

def pattern(name, fields):
    return re.compile(name+r" schema=1 "+" ".join(k+"=("+ (MS if k.endswith("_ms") else N)+")" for k in fields)+r"$")

RULES={
    "Q4R_TOPK_TIE_SCAN":("topk.tie_dispatch",re.compile(r"Q4R_TOPK_TIE_SCAN active=1 rows=([1-8]) cols=([0-9]{1,5}) k=512 block=1024$"),("rows","cols")),
    "Q4R_TOPK_TIE_SCAN_CHECK":("topk.tie_check",re.compile(r"Q4R_TOPK_TIE_SCAN_CHECK pass=1 rows=([1-8]) cols=([0-9]{1,5}) k=512 active_rows=([0-8]) ties=([0-9]{1,4})$"),("rows","cols","active_rows","ties")),
    "Q4R_FLASH_LOWBIT_DEFAULT":("flash.lowbit_default",re.compile(r"Q4R_FLASH_LOWBIT_DEFAULT schema=1 family=([0-2]) enabled=([01])$"),("family","enabled")),
    "Q4R_FLASH_LOWBIT_REUSE":("flash.lowbit_reuse",re.compile(r"Q4R_FLASH_LOWBIT_REUSE active=1 kind=([1-4]) K=(640|2560) M=(640|2560) tokens=([2-8]) capacity=([248]) experts=512 picks=10$"),("kind","K","M","tokens","capacity")),
    "Q4R_FLASH_LOWBIT_REUSE_CHECK":("flash.lowbit_check",re.compile(r"Q4R_FLASH_LOWBIT_REUSE_CHECK pass=1 kind=([1-4]) K=(640|2560) M=(640|2560) tokens=([2-8]) capacity=([248])$"),("kind","K","M","tokens","capacity")),
    "Q4R_QSA_DPP_DEFAULT":("qsa.dpp_default",re.compile(r"Q4R_QSA_DPP_DEFAULT schema=1 family=([0-2]) enabled=([01])$"),("family","enabled")),
    "Q4R_QSA_DPP":("qsa.dpp",re.compile(r"Q4R_QSA_DPP active=1 blocks=([0-9]{1,5}) queries=([1-8]) pair=([01])$"),("blocks","queries","pair")),
    "Q4R_QSA_DPP_CHECK":("qsa.dpp_check",re.compile(r"Q4R_QSA_DPP_CHECK pass=1 queries=([1-8]) pair=([01])$"),("queries","pair")),
    "Q4R_FLASH_Q8_DEFAULT":("flash.q8_default",re.compile(r"Q4R_FLASH_Q8_DEFAULT schema=1 family=([0-2]) enabled=([01])$"),("family","enabled")),
    "Q4R_FLASH_Q8_REUSE":("flash.q8_reuse",re.compile(r"Q4R_FLASH_Q8_REUSE active=1 K=(640|2560) M=(640|2560) tokens=([2-8]) capacity=([248]) experts=512 picks=10$"),("K","M","tokens","capacity")),
    "Q4R_FLASH_Q8_REUSE_CHECK":("flash.q8_check",re.compile(r"Q4R_FLASH_Q8_REUSE_CHECK pass=1 K=(640|2560) M=(640|2560) tokens=([2-8]) capacity=([248])$"),("K","M","tokens","capacity")),
    "Q4R_QSA_PAIR_DEFAULT":("qsa.pair_default",re.compile(r"Q4R_QSA_PAIR_DEFAULT schema=1 family=([0-2]) enabled=([01])$"),("family","enabled")),
    "Q4R_QSA_PAIR_DECODE":("qsa.pair",re.compile(r"Q4R_QSA_PAIR_DECODE active=1 blocks=([0-9]{1,5}) queries=([1-4]) keys_per_wave=2$"),("blocks","queries")),
    "Q4R_QSA_PAIR_DECODE_CHECK":("qsa.pair_check",re.compile(r"Q4R_QSA_PAIR_DECODE_CHECK pass=1 queries=([1-4])$"),("queries",)),
    "Q4R_REQUEST":("runtime.request",pattern("Q4R_REQUEST",REQUEST),REQUEST),
    "Q4R_DECODE_PROGRESS":("runtime.progress",pattern("Q4R_DECODE_PROGRESS",PROGRESS),PROGRESS),
    "Q4R_SERVER_WINDOW":("runtime.window",pattern("Q4R_SERVER_WINDOW",WINDOW),WINDOW),
    "Q4R_RUNTIME_DEFAULTS":("runtime.defaults",re.compile(r"Q4R_RUNTIME_DEFAULTS schema=1 family=([0-2]) skip_clone=([01]) tail_init=([01]) log=([01])$"),("family","skip_clone","tail_init","log")),
    "Q4R_SPEC_NORMALIZED":("runtime.normalized",re.compile(r"Q4R_SPEC_NORMALIZED schema=1 old=2 new=1 kind=([12])$"),("kind",)),
    "Q4R_MOE_TAIL_INIT":("runtime.tail",re.compile(r"Q4R_MOE_TAIL_INIT active=1 experts=(256|512) J=(16|32|48|64|128) tokens=([0-9]{1,5}) slots=([0-9]{1,6})$"),("experts","J","tokens","slots")),
    "Q4R_MOE_TAIL_INIT_CHECK":("runtime.tail_check",re.compile(r"Q4R_MOE_TAIL_INIT_CHECK pass=1 experts=(256|512) J=(16|32|48|64|128)$"),("experts","J")),
}

# Buckets are assigned from the occupied context at the end of the event.
# They are not start-context controlled benchmark cells.
def context_band(ctx):
    return next((str(b) for b in (16384,32768,65536,131072,170000,200000,226000,262144) if ctx<b),"262144+")

def rate(n,elapsed,scale):
    return scale*n/elapsed if elapsed>0 else None

def add_final(bucket,row):
    bucket["events"]+=1
    for key in ("gen","pp","cached","drafted","accepted","verifies","clone_kept","clone_skipped","restores"):
        bucket[key]+=row[key]
    # Include only events with valid duration in the weighted rate's numerator.
    if row["gen_ms"]>0:
        bucket["decode_tokens_timed"]+=max(0,row["gen"]-1)
        bucket["decode_us"]+=round(row["gen_ms"]*1000)
    if row["pp_ms"]>0:
        bucket["prefill_tokens_timed"]+=row["pp"]
        bucket["prefill_us"]+=round(row["pp_ms"]*1000)

def final_summary(bucket):
    return dict(bucket,weighted_decode_tps=rate(bucket["decode_tokens_timed"],bucket["decode_us"],1e6),
                weighted_prefill_tps=rate(bucket["prefill_tokens_timed"],bucket["prefill_us"],1e6),
                weighted_draft_acceptance=rate(bucket["accepted"],bucket["drafted"],1),
                prompt_cache_fraction=rate(bucket["cached"],bucket["cached"]+bucket["pp"],1),
                mean_accepted_per_verify=rate(bucket["accepted"],bucket["verifies"],1))

class RuntimeEvidence:
    def __init__(self):
        self.speculation=SpeculationObservations()
        self.requests=collections.deque(maxlen=32)
        self.progress=collections.deque(maxlen=32)
        self.windows=collections.deque(maxlen=32)
        self.window_totals=collections.Counter()
        self.final_totals=collections.Counter()
        self.bands=collections.defaultdict(collections.Counter)
        self.progress_bands=collections.defaultdict(collections.Counter)
        self.progress_extrema={}
        self.aggregate=collections.Counter()
        self.target_progress=collections.Counter()
        self.target_progress_extrema=None
        self.target_final=collections.Counter()
        self.target_final_context_extrema=None

    def consume(self, marker):
        rule=RULES.get(marker.split(" ",1)[0])
        if rule is None:
            return None
        key,rx,fields=rule
        m=rx.fullmatch(marker)
        if not m:
            return "runtime.invalid",{}
        row={k:float(v) if k.endswith("_ms") else int(v) for k,v in zip(fields,m.groups())}
        if key in ("runtime.request","runtime.progress"):
            if row["accepted"]>row["drafted"] or row["ctx"]>2**31-1:
                return "runtime.invalid",{}
            if key=="runtime.request":
                if row["restores"]>row["clone_kept"]:
                    return "runtime.invalid",{}
                # Same first-token exclusion as upstream server_slot_stats.
                row["decode_tps"]=(1000*max(0,row["gen"]-1)/row["gen_ms"] if row["gen_ms"] else None)
                row["prefill_tps"]=(1000*row["pp"]/row["pp_ms"] if row["pp_ms"] else None)
                row["acceptance"]=(row["accepted"]/row["drafted"] if row["drafted"] else None)
                self.requests.append(row)
                for k in ("gen","pp","cached","drafted","accepted","verifies","clone_kept","clone_skipped","restores"):
                    self.final_totals[k]+=row[k]
                self.final_totals["events"]+=1
                band=next((str(b) for b in (16384,65536,131072,200000,262144) if row["ctx"]<b),"262144+")
                self.bands[band]["events"]+=1
                self.bands[band]["generated"]+=row["gen"]
                self.bands[band]["clone_skipped"]+=row["clone_skipped"]
                add_final(self.aggregate,row)
                if 190000<=row["ctx"]<=210000:
                    add_final(self.target_final,row)
                    old=self.target_final_context_extrema or (row["ctx"],row["ctx"])
                    self.target_final_context_extrema=(min(old[0],row["ctx"]),max(old[1],row["ctx"]))
                # Separate finer-grained context distribution, retaining older summary keys.
                add_final(self.progress_bands.setdefault("final:"+context_band(row["ctx"]),collections.Counter()),row)
            else:
                if not row["window_us"] or row["window_tokens"]>row["gen"]:
                    return "runtime.invalid",{}
                row["window_tps"]=1e6*row["window_tokens"]/row["window_us"]
                self.progress.append(row)
                band=context_band(row["ctx"])
                bucket=self.progress_bands["progress:"+band]
                bucket["events"]+=1
                bucket["tokens"]+=row["window_tokens"]
                bucket["wall_us"]+=row["window_us"]
                old=self.progress_extrema.get(band,(row["window_tps"],row["window_tps"]))
                self.progress_extrema[band]=(min(old[0],row["window_tps"]),max(old[1],row["window_tps"]))
                if 190000<=row["ctx"]<=210000:
                    b=self.target_progress
                    b["events"]+=1;b["tokens"]+=row["window_tokens"];b["wall_us"]+=row["window_us"]
                    # Compare exact integer counts against target rate, not rounded floating display.
                    for goal in (50,60,80):
                        if row["window_tokens"]*1000000>=goal*row["window_us"]:
                            b["windows_at_least_"+str(goal)]+=1
                            b["tokens_at_least_"+str(goal)]+=row["window_tokens"]
                            b["wall_us_at_least_"+str(goal)]+=row["window_us"]
                    x=self.target_progress_extrema or (row["ctx"],row["ctx"],row["window_tps"],row["window_tps"])
                    self.target_progress_extrema=(min(x[0],row["ctx"]),max(x[1],row["ctx"]),min(x[2],row["window_tps"]),max(x[3],row["window_tps"]))
            self.speculation.consume(key,row)
        elif key=="runtime.window":
            if not 1<=row["passes"]<=64 or not row["wall_us"]:
                return "runtime.invalid",{}
            self.windows.append(row)
            self.window_totals.update(row)
        elif key in ("topk.tie_dispatch","topk.tie_check"):
            if not 8192<=row["cols"]<=65536:
                return "runtime.invalid",{}
            if key=="topk.tie_check":
                a,t=row["active_rows"],row["ties"]
                if a>row["rows"] or not 128*a<=t<=512*a or (a and row["cols"]<=15360):
                    return "runtime.invalid",{}
                key+=f".{int(a>0)}"
            key+=f".{row['rows']}"
        elif key in ("qsa.dpp","qsa.dpp_check"):
            if row["pair"] and row["queries"]>4:
                return "runtime.invalid",{}
            if key=="qsa.dpp" and not (8192 if row["pair"] else 2048)<=row["blocks"]<=65536:
                return "runtime.invalid",{}
            key+=f".{row['pair']}.{row['queries']}"
        elif key in ("flash.lowbit_reuse","flash.lowbit_check"):
            t=row["tokens"]
            if row["K"]==row["M"] or (row["kind"]==4 and row["K"]!=2560) or row["capacity"]!=(2 if t==2 else 4 if t<=4 else 8):
                return "runtime.invalid",{}
            key+=f".{row['kind']}.{row['K']}.{row['tokens']}"
        elif key in ("flash.q8_reuse","flash.q8_check"):
            t=row["tokens"]
            if row["K"]==row["M"] or row["capacity"]!=(2 if t==2 else 4 if t<=4 else 8):
                return "runtime.invalid",{}
            key+=f".{row['K']}.{row['tokens']}"
        elif key in ("qsa.pair","qsa.pair_check"):
            if key=="qsa.pair" and not 8192<=row["blocks"]<=65536:
                return "runtime.invalid",{}
            key+=f".{row['queries']}"
        elif key.startswith("runtime.tail"):
            if key=="runtime.tail":
                n,j,experts=row["tokens"],row["J"],row["experts"]
                if not 8192<=n<=32768 or row["slots"]!=(n*(8 if experts==256 else 10)+j-1)//j+experts:
                    return "runtime.invalid",{}
            key+=f".{row['experts']}.{row['J']}"
        return key,row

    def target_summary(self):
        b=self.target_progress
        x=self.target_progress_extrema
        f=self.target_final_context_extrema
        return dict(context_end_min_inclusive=190000,context_end_max_inclusive=210000,
            progress=dict(events=b["events"],tokens=b["tokens"],wall_us=b["wall_us"],
                weighted_tps=rate(b["tokens"],b["wall_us"],1e6),
                min_context_end=x[0] if x else None,max_context_end=x[1] if x else None,
                min_window_tps=x[2] if x else None,max_window_tps=x[3] if x else None,
                thresholds={str(goal):dict(windows=b["windows_at_least_"+str(goal)],
                    tokens=b["tokens_at_least_"+str(goal)],wall_us=b["wall_us_at_least_"+str(goal)])
                    for goal in (50,60,80)}),
            final_events=dict(final_summary(self.target_final),
                min_context_end=f[0] if f else None,max_context_end=f[1] if f else None),
            limitations=["Selection by ending occupied context only, not a controlled 200K interval.",
                         "Separate progress windows and full final events; do not sum or equate them.",
                         "Threshold counts describe observed windows, not uninterrupted speed or stability."])
    def summary(self):
        return {"recent_request_events":list(self.requests),"recent_progress":list(self.progress),
                "recent_server_windows":list(self.windows),"server_window_totals":dict(self.window_totals),
                "final_event_totals":dict(self.final_totals),
                "final_context_upper_bound_bands":{k:dict(v) for k,v in self.bands.items()},
                "weighted_final_events":final_summary(self.aggregate),
                "target_context_end_observations":self.target_summary(),
                "speculation_counter_observations":self.speculation.summary(),
                "weighted_final_by_context_end":{k[6:]:final_summary(v) for k,v in self.progress_bands.items() if k.startswith("final:")},
                "weighted_progress_by_context_end":{k[9:]:dict(v,weighted_tps=rate(v["tokens"],v["wall_us"],1e6),
                    min_window_tps=self.progress_extrema[k[9:]][0],max_window_tps=self.progress_extrema[k[9:]][1])
                    for k,v in self.progress_bands.items() if k.startswith("progress:")},
                "limitations":["Final log events, not independently identified requests. Context is final occupied token count, not allocated window.",
                    "Server windows are process-wide CPU wall-time observations, may span requests and idle gaps; categories are not disjoint GPU timings.",
                    "Decode excludes first token from the prompt logits; only nonzero valid time yields rate. Recent samples are bounded.",
                    "Weighted rates sum token counts and elapsed time, not arithmetic means of rates. Final and progress events are separate and must not be added together.",
                    "Context buckets use ending occupied token count, not the starting context or a synchronized GPU sample; a window can cross a boundary. Repeated/copied logs can duplicate events.",
                    "No raw lines, paths, request IDs, prompt text or generated text."]}
