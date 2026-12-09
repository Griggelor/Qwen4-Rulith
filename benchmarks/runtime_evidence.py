"""Bounded numeric Test12 telemetry, no raw log content or user identifiers."""
import collections
import re

N=r"[0-9]{1,16}"
MS=N+r"\.[0-9]{3}"
COMMON=("ctx","cached","pp","gen","drafted","accepted","verifies")
REQUEST=COMMON+("pp_ms","gen_ms","clone_kept","clone_skipped","restores")
PROGRESS=COMMON+("window_tokens","window_us","clone_skipped","restores")
WINDOW=("passes","rows","wall_us","draft_us","decode_us","catchup_us","sample_us","gap_us")

def pattern(name, fields):
    return re.compile(name+r" schema=1 "+" ".join(k+"=("+ (MS if k.endswith("_ms") else N)+")" for k in fields)+r"$")

RULES={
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

class RuntimeEvidence:
    def __init__(self):
        self.requests=collections.deque(maxlen=32)
        self.progress=collections.deque(maxlen=32)
        self.windows=collections.deque(maxlen=32)
        self.window_totals=collections.Counter()
        self.final_totals=collections.Counter()
        self.bands=collections.defaultdict(collections.Counter)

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
            else:
                if not row["window_us"] or row["window_tokens"]>row["gen"]:
                    return "runtime.invalid",{}
                row["window_tps"]=1e6*row["window_tokens"]/row["window_us"]
                self.progress.append(row)
        elif key=="runtime.window":
            if not 1<=row["passes"]<=64 or not row["wall_us"]:
                return "runtime.invalid",{}
            self.windows.append(row)
            self.window_totals.update(row)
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

    def summary(self):
        return {"recent_request_events":list(self.requests),"recent_progress":list(self.progress),
                "recent_server_windows":list(self.windows),"server_window_totals":dict(self.window_totals),
                "final_event_totals":dict(self.final_totals),
                "final_context_upper_bound_bands":{k:dict(v) for k,v in self.bands.items()},
                "limitations":["Final log events, not independently identified requests. Context is final occupied token count, not allocated window.",
                    "Server windows are process-wide CPU wall-time observations, may span requests and idle gaps; categories are not disjoint GPU timings.",
                    "Decode excludes first token from the prompt logits; only nonzero valid time yields rate. Recent samples are bounded.",
                    "No raw lines, paths, request IDs, prompt text or generated text."]}
