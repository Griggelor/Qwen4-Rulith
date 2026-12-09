"""Local-only direct llama-server benchmark. No prompt or output text is persisted."""
import argparse
import hashlib
import json
import math
import statistics
import time
import urllib.request
from pathlib import Path
from benchmark_modes import MODES, validate_sampling_mode
from urllib.parse import urlsplit


DEFAULT_SUFFIX = "\n\nContinue the preceding material with a detailed technical explanation.\n"
SAMPLING_PROFILES = ("greedy", "sampled")


def suffix_text(path=None):
    text = DEFAULT_SUFFIX if path is None else path.read_text(encoding="utf-8")
    if not text.strip() or len(text.encode("utf-8")) > 1024*1024:
        raise ValueError("empty or oversized benchmark suffix")
    return text


def suffix_identity(path=None):
    return hashlib.sha256(suffix_text(path).encode("utf-8")).hexdigest()


def sampling_settings(profile, output_tokens, seed):
    if profile not in SAMPLING_PROFILES or type(seed) is not int or not 0 <= seed < 2**32-1:
        raise ValueError("invalid explicit sampling profile or seed")
    if type(output_tokens) is not int or output_tokens <= 0:
        raise ValueError("positive output budget required")
    return {"temperature": 0.0 if profile == "greedy" else 0.7, "seed": seed,
            "top_k": 1 if profile == "greedy" else 40, "top_p": 1.0 if profile == "greedy" else 0.95,
            "min_p": 0.0, "repeat_penalty": 1.0, "presence_penalty": 0.0,
            "frequency_penalty": 0.0, "ignore_eos": True, "cache_prompt": False,
            "stream": False, "return_tokens": True, "id_slot": 0, "n_predict": output_tokens}


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()


def endpoint(base):
    url = urlsplit(base)
    if (url.scheme != "http" or url.hostname not in ("localhost", "127.0.0.1", "::1")
            or url.username or url.password or url.path not in ("", "/")
            or url.query or url.fragment):
        raise ValueError("use a dedicated loopback HTTP llama-server")
    return base.rstrip("/")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def post(base, route, body, timeout):
    request = urllib.request.Request(endpoint(base) + route,
                                     data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=timeout) as response:
        return json.load(response)


def token_ids(response):
    tokens = response["tokens"]
    if not isinstance(tokens, list) or not tokens or any(type(t) is not int or t < 0 for t in tokens):
        raise ValueError("invalid tokenizer response")
    return tokens


def make_prompt(corpus, suffix, length):
    if length <= len(suffix) or len(corpus) < length - len(suffix):
        raise ValueError("corpus too short or suffix too long; no synthetic repetition")
    return corpus[:length - len(suffix)] + suffix


def validate_speculation(timings, mode):
    """Pinned server emits both fields iff it generated draft tokens."""
    has_draft = "draft_n" in timings
    has_accepted = "draft_n_accepted" in timings
    if has_draft != has_accepted:
        raise ValueError("incomplete speculative counters")
    if has_draft:
        drafted, accepted = timings["draft_n"], timings["draft_n_accepted"]
        if (type(drafted) is not int or type(accepted) is not int
                or drafted <= 0 or not 0 <= accepted <= drafted):
            raise ValueError("invalid speculative counters")
        if mode == "off":
            raise ValueError("draft tokens generated in declared MTP-off run")
        return {"drafted": drafted, "accepted": accepted,
                "acceptance_fraction": accepted / drafted,
                "evidence": "DRAFT_COUNTERS_PRESENT"}
    if mode != "off":
        raise ValueError("no draft counters in declared MTP-on run; active draft not established")
    return {"drafted": 0, "accepted": 0, "acceptance_fraction": None,
            "evidence": "NO_DRAFT_COUNTERS_REPORTED"}


DECODE_RATE_BASIS = "pinned_server_gen_steps_exclude_first"

def decode_steps_tps(output, timings):
    # Pinned Rulith server-common.h n_gen_steps() = n_gen - 1:
    # token 1 comes from the last prompt batch logits, not decode.
    ms=timings.get("predicted_ms")
    if type(output) is not int or output<2 or type(ms) not in (int,float) or not math.isfinite(ms) or ms<=0:
        raise ValueError("decode throughput requires at least two output tokens and positive duration")
    rate=(output-1)*1000/ms
    if not math.isfinite(rate) or rate<=0:
        raise ValueError("invalid derived decode throughput")
    if "predicted_per_second" in timings:
        reported=timings["predicted_per_second"]
        if type(reported) not in (int,float) or not math.isfinite(reported) or not math.isclose(reported,rate,rel_tol=1e-6,abs_tol=1e-6):
            raise ValueError("server decode rate differs from pinned timing contract")
    return rate

def validate_response(result, length, output, elapsed, mtp_mode="off"):
    if result.get("truncated") is not False or result.get("tokens_evaluated") != length:
        raise ValueError("actual prompt length mismatch or context truncation")
    t = result["timings"]
    if t.get("cache_n") != 0 or t.get("prompt_n") != length:
        raise ValueError("cold prompt was not fully processed")
    n = result["tokens_predicted"]
    if type(n) is not int or n != output or t.get("predicted_n") != n or result.get("stop_type") != "limit":
        raise ValueError("generation did not meet fixed output budget")
    tokens = token_ids(result)
    if len(tokens) != n:
        raise ValueError("returned token count mismatch")
    for k in ("prompt_ms", "predicted_ms"):
        if type(t.get(k)) not in (int, float) or not math.isfinite(t[k]) or t[k] <= 0:
            raise ValueError("invalid timing: " + k)
    rate=decode_steps_tps(n,t)
    if type(elapsed) not in (int,float) or not math.isfinite(elapsed) or elapsed<=0:
        raise ValueError("invalid request duration")
    return {"prompt_tokens": length, "output_tokens": n, "decode_steps": n-1,
            "prefill_tps": length * 1000 / t["prompt_ms"],
            "decode_tps": rate, "decode_rate_basis": DECODE_RATE_BASIS,
            "end_to_end_output_tps": n/elapsed,
            "request_seconds": elapsed, "timings": {k:t[k] for k in ("cache_n","prompt_n","predicted_n","prompt_ms","predicted_ms","predicted_per_second","draft_n","draft_n_accepted") if k in t},
            "output_token_hash": digest(tokens),
            "speculation": validate_speculation(t, mtp_mode)}


def run(args):
    validate_sampling_mode(args.mtp,args.sampling_profile)
    base = endpoint(args.url)
    corpus = token_ids(post(base, "/tokenize", {
        "content": args.corpus.read_text(encoding="utf-8"),
        "add_special": True, "parse_special": False}, args.timeout))
    task_text = suffix_text(args.suffix_file)
    suffix_hash = hashlib.sha256(task_text.encode("utf-8")).hexdigest()
    suffix = token_ids(post(base, "/tokenize", {
        "content": task_text,
        "add_special": False, "parse_special": False}, args.timeout))
    if args.repeats < 1 or args.output_tokens < 2 or args.timeout <= 0:
        raise ValueError("positive repeats, output budget and timeout required")
    if len(set(args.contexts)) != len(args.contexts):
        raise ValueError("duplicate context lengths")
    prompts = {n: make_prompt(corpus, suffix, n) for n in args.contexts}
    if any(n + args.output_tokens >= args.context_window for n in prompts):
        raise ValueError("requested context and output do not fit")
    settings = sampling_settings(args.sampling_profile, args.output_tokens, args.seed)
    rows = []
    # Warmup at smallest context; excluded from statistics.
    for n, repeat in [(min(prompts), -1)] + [(n, i) for n in prompts for i in range(args.repeats)]:
        start = time.monotonic()
        result = post(base, "/completion", dict(settings, prompt=prompts[n]), args.timeout)
        row = validate_response(result, n, args.output_tokens, time.monotonic() - start, args.mtp)
        row.update(repeat=repeat, prompt_token_hash=digest(prompts[n]))
        rows.append(row)
        print(f"context={n} repeat={repeat} decode={row['decode_tps']:.2f} t/s", flush=True)
    summary = {}
    for n in prompts:
        measured = [r for r in rows if r["prompt_tokens"] == n and r["repeat"] >= 0]
        rates = [r["decode_tps"] for r in measured]
        drafted = sum(r["speculation"]["drafted"] for r in measured)
        accepted = sum(r["speculation"]["accepted"] for r in measured)
        summary[str(n)] = {"median_decode_tps": statistics.median(rates), "min": min(rates), "max": max(rates),
                           "draft_tokens_total": drafted, "draft_accepted_total": accepted,
                           "weighted_draft_acceptance_fraction": accepted / drafted if drafted else None,
                           "aggregate_decode_tps": sum(r["decode_steps"] for r in measured) * 1000 /
                                                   sum(r["timings"]["predicted_ms"] for r in measured)}
    report = {"schema": 3, "decode_rate_basis": DECODE_RATE_BASIS, "mode": "raw_completion_" + args.sampling_profile + "_cold", "run_label": args.label,
              "sampling_profile":args.sampling_profile, "seed":args.seed, "suffix_sha256":suffix_hash,
              "context_window_declared": args.context_window,
              "model_identity_declared": args.model_identity, "engine_identity_declared": args.engine_identity,
              "mtp_mode_declared": args.mtp, "sampling_requested": settings,
              "speculation_note": "Counters establish draft activity, not head identity or fixed cap; verify effective server flags and logs.",
              "rows": rows, "summary": summary}
    # Never overwrite existing evidence.
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", default="http://127.0.0.1:8080")
    p.add_argument("--corpus", required=True, type=Path)
    p.add_argument("--suffix-file", type=Path)
    p.add_argument("--sampling-profile", choices=SAMPLING_PROFILES, default="greedy")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--label", required=True)
    p.add_argument("--model-identity", required=True, help="Local model hash manifest identifier")
    p.add_argument("--engine-identity", required=True, help="Local engine version/hash identifier")
    p.add_argument("--mtp", required=True, choices=MODES)
    p.add_argument("--contexts", type=int, nargs="+", default=[8192, 200000])
    p.add_argument("--context-window", type=int, default=262144)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--output-tokens", type=int, default=512)
    p.add_argument("--timeout", type=float, default=1800)
    args = p.parse_args()
    run(args)


if __name__ == "__main__":
    main()
