"""Developer-only TTFT observation on an explicitly dedicated loopback server.

Pinned raw /completion SSE emits partial tokens only for complete UTF-8
chunks and may send prompt-progress/begin events before generation. Measure
first delivered generation token and first nonempty content separately;
neither is the internal first sampled token. No streaming parity claim.
"""
import argparse,json,math,time,urllib.request
from pathlib import Path
from benchmark_modes import MODES
from direct_bench import (NoRedirect,endpoint,post,token_ids,make_prompt,
    suffix_text,sampling_settings,digest,decode_steps_tps,validate_speculation)

MAX_LINE=2*1024**2
MAX_RECORDS=1_000_000
FINAL_FIELDS=("stop","tokens","id_slot","tokens_predicted","tokens_evaluated",
              "truncated","stop_type","timings")


def observe(lines, *, started, clock, prompt_tokens, output_tokens, mode, cached_limit):
    first_token=first_content=None
    partial_count=token_events=progress_events=0
    final=None
    last_count=0
    for raw in lines:
        arrival=clock()-started
        if not math.isfinite(arrival) or arrival<0 or len(raw)>MAX_LINE:
            raise ValueError("invalid stream timing or oversized SSE line")
        line=raw.strip()
        if not line or line.startswith(b":"):
            continue
        if line==b"data: [DONE]":
            if final is None:raise ValueError("SSE ended without final counters")
            break
        if final is not None or not line.startswith(b"data:"):
            raise ValueError("unexpected native SSE framing")
        partial_count+=1
        if partial_count>MAX_RECORDS:raise ValueError("too many stream records")
        try:
            row=json.loads(line[5:])
        except (ValueError,UnicodeError):
            raise ValueError("invalid native SSE JSON") from None
        if not isinstance(row,dict) or type(row.get("stop")) is not bool:
            raise ValueError("invalid native SSE record")
        if row.get("tokens_evaluated")!=prompt_tokens:
            raise ValueError("stream prompt token count differs")
        n=row.get("tokens_predicted")
        if type(n) is not int or not last_count<=n<=output_tokens:
            raise ValueError("invalid stream generation counters")
        last_count=n
        if row["stop"]:
            final=row
            elapsed=arrival
            continue
        if "prompt_progress" in row:
            progress_events+=1
            continue
        tokens=row.get("tokens")
        if not isinstance(tokens,list) or any(type(t) is not int or t<0 for t in tokens):
            raise ValueError("invalid partial tokens")
        if not tokens:
            # Pinned begin records may be empty; do not time them as output.
            continue
        if len(tokens)!=1 or n<=0 or not isinstance(row.get("content"),str):
            raise ValueError("invalid delivered token event")
        token_events+=1
        if token_events>n:raise ValueError("too many delivered token events")
        if first_token is None:first_token=arrival
        if first_content is None and row["content"]:first_content=arrival
    if final is None or first_token is None:
        raise ValueError("stream did not produce generation and final evidence")
    if (final.get("id_slot")!=0 or final.get("truncated") is not False
            or final.get("stop_type")!="limit" or final.get("tokens_predicted")!=output_tokens
            or final.get("tokens")!=[]):
        raise ValueError("unexpected final stream geometry or stop")
    timings=final.get("timings")
    if not isinstance(timings,dict):raise ValueError("missing final timings")
    cached,processed=timings.get("cache_n"),timings.get("prompt_n")
    if (type(cached) is not int or type(processed) is not int or
            not 0<=cached<=cached_limit or processed<0 or cached+processed!=prompt_tokens
            or timings.get("predicted_n")!=output_tokens):
        raise ValueError("stream cache or generation counters inconsistent")
    pp=timings.get("prompt_ms")
    if type(pp) not in (int,float) or not math.isfinite(pp) or pp<0 or (processed and pp<=0):
        raise ValueError("invalid stream prompt time")
    if elapsed<=0 or first_token>elapsed or (first_content is not None and not first_token<=first_content<=elapsed):
        raise ValueError("inconsistent stream latency")
    return dict(prompt_tokens=prompt_tokens,output_tokens=output_tokens,cached_tokens=cached,
                processed_tokens=processed,known_prefix_limit=cached_limit,
                first_delivered_token_seconds=first_token,first_nonempty_content_seconds=first_content,
                request_to_final_seconds=elapsed,server_prompt_ms=pp,decode_tps=decode_steps_tps(output_tokens,timings),
                delivered_token_events=token_events,prompt_progress_events=progress_events,
                speculation=validate_speculation(timings,mode),
                state="STREAM_LATENCY_OBSERVATION_ONLY")


def stream_request(base,prompt,settings,mode,cache,timeout):
    payload=dict(settings,prompt=prompt,stream=True,cache_prompt=cache,response_fields=list(FINAL_FIELDS))
    req=urllib.request.Request(endpoint(base)+"/completion",data=json.dumps(payload).encode(),
        headers={"Content-Type":"application/json","Accept":"text/event-stream"})
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    started=time.monotonic()
    with opener.open(req,timeout=timeout) as response:
        if response.headers.get_content_type()!="text/event-stream":
            raise ValueError("expected native SSE response")
        lines=iter(lambda:response.readline(MAX_LINE+1),b"")
        return observe(lines,started=started,clock=time.monotonic,prompt_tokens=len(prompt),
                       output_tokens=settings["n_predict"],mode=mode,cached_limit=len(prompt) if cache else 0)


def run(args):
    if not args.dedicated_server:
        raise ValueError("explicit dedicated server confirmation required; never target productive Studio")
    if not 128<=args.context<=226000 or not 2<=args.output_tokens<=512 or args.context+args.output_tokens>=262144 or not 1<=args.repeats<=10 or args.timeout<=0:
        raise ValueError("invalid bounded latency settings")
    base=endpoint(args.url)
    if args.out.exists() or args.corpus.stat().st_size>32*1024**2:
        raise ValueError("new report and bounded public corpus required")
    corpus=token_ids(post(base,"/tokenize",dict(content=args.corpus.read_text(encoding="utf-8"),
                                              add_special=True,parse_special=False),args.timeout))
    suffix=token_ids(post(base,"/tokenize",dict(content=suffix_text(),add_special=False,parse_special=False),args.timeout))
    prompt=make_prompt(corpus,suffix,args.context)
    settings=sampling_settings("greedy",args.output_tokens,args.seed)
    rows=[]
    report=dict(schema=1,state="IN_PROGRESS",mode_declared=args.mode,context=args.context,
                prompt_token_hash=digest(prompt),output_tokens=args.output_tokens,seed=args.seed,rows=rows,
                limitations=["Dedicated loopback observation, not authenticated model/runtime identity or release acceptance.",
                    "First delivered token/nonempty content event, not internal first sampled token; incomplete UTF-8 can delay delivery.",
                    "Progress/begin messages are not generated output. Streaming may omit token events, so no greedy token parity is claimed.",
                    "Cold then identical-prompt warm per repeat; serial ordering and separate probe from normal throughput.",
                    "No raw stream, prompt or token IDs retained."])
    def save():
        tmp=args.out.with_suffix(args.out.suffix+".tmp")
        tmp.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        tmp.replace(args.out)
    # Reserve the report path before the first measurement.
    with args.out.open("x",encoding="utf-8") as f:json.dump(report,f,allow_nan=False)
    try:
        for i in range(args.repeats):
            for cache in (False,True):
                row=stream_request(base,prompt,settings,args.mode,cache,args.timeout)
                rows.append(dict(repeat=i,arm="warm" if cache else "cold",**row))
                save()
        report["state"]="STREAM_LATENCY_OBSERVATION_ONLY"
    except BaseException:
        report["state"]="INCOMPLETE"
        raise
    finally:
        save()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url",required=True)
    p.add_argument("--corpus",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--dedicated-server",action="store_true")
    p.add_argument("--mode",choices=MODES,default="off")
    p.add_argument("--context",type=int,default=200000)
    p.add_argument("--output-tokens",type=int,default=128)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--timeout",type=float,default=3600)
    run(p.parse_args())


if __name__=="__main__":main()
