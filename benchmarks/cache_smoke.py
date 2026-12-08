"""Read-only client-side cache correctness smoke on a DEDICATED single-slot server.

Exercises actual cache reuse/invalidation; does not launch/stop a server, persist
prompt/token content or change any backend files. Never target productive Unsloth.
"""
import argparse
import json
import math
import time
from pathlib import Path

from direct_bench import digest, endpoint, make_prompt, post, token_ids, validate_speculation


def prefix_length(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return min(len(a), len(b))


def validate(result, prompt, output, mtp, cached_limit, elapsed):
    n = len(prompt)
    t = result["timings"]
    if result.get("truncated") is not False or result.get("tokens_evaluated") != n:
        raise ValueError("actual prompt length mismatch or truncation")
    cached, processed = t.get("cache_n"), t.get("prompt_n")
    if type(cached) is not int or type(processed) is not int or cached < 0 or processed < 0:
        raise ValueError("invalid cache counters")
    if cached > cached_limit:
        raise ValueError("cache exceeds unchanged prefix; unsafe or uncontrolled reuse")
    if cached + processed != n:
        raise ValueError("cached and processed token counts do not cover prompt")
    tokens = token_ids(result)
    if (len(tokens) != output or result.get("tokens_predicted") != output
            or t.get("predicted_n") != output or result.get("stop_type") != "limit"):
        raise ValueError("generation did not meet fixed output budget")
    for key in ("prompt_ms", "predicted_ms"):
        value = t.get(key)
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError("invalid timing: " + key)
    if t["predicted_ms"] <= 0 or not math.isfinite(elapsed) or elapsed <= 0:
        raise ValueError("invalid decode or request time")
    row = {"prompt_tokens": n, "prompt_token_hash": digest(prompt),
           "cached_tokens": cached, "processed_tokens": processed, "max_unchanged_prefix": cached_limit,
           "output_tokens": output, "output_token_hash": digest(tokens),
           "prompt_ms": t["prompt_ms"], "decode_ms": t["predicted_ms"],
           "request_seconds": elapsed, "speculation": validate_speculation(t, mtp)}
    return row, tokens


def execute(base_prompt, extension, replacement, output, mtp, request):
    """The request callback takes exact token IDs and cache_prompt, returns response/time."""
    extended = base_prompt + extension
    edit_at = len(base_prompt) * 9 // 10
    if not extension or not 0 < edit_at < len(base_prompt) or replacement == extended[edit_at]:
        raise ValueError("invalid append/edit stimulus")
    edited = extended.copy()
    edited[edit_at] = replacement
    rows = {}
    cases = []
    def call(name, prompt, cache, limit):
        result, elapsed = request(prompt, cache)
        row, tokens = validate(result, prompt, output, mtp, limit, elapsed)
        rows[name] = row
        return tokens
    def compare(name, warm, cold):
        w, c = rows[warm], rows[cold]
        equal = w["output_token_hash"] == c["output_token_hash"]
        state = ("OUTPUT_DIVERGENCE_REVIEW_REQUIRED" if not equal else
                 "MATCH_WITH_REUSE" if w["cached_tokens"] else "MATCH_WITHOUT_REUSE")
        cases.append({"case": name, "state": state, "warm": warm, "cold": cold,
                      "output_hash_match": equal, "reused_tokens": w["cached_tokens"],
                      "unchanged_prefix_limit": w["max_unchanged_prefix"]})
    call("base_cold", base_prompt, False, 0)
    prev = call("base_warm", base_prompt, True, len(base_prompt))
    compare("identical", "base_warm", "base_cold")
    # The slot may retain some generated tokens. Never allow more than the
    # longest possible known prefix (including the previous output).
    append_limit = prefix_length(base_prompt + prev, extended)
    call("append_warm", extended, True, append_limit)
    call("append_cold", extended, False, 0)
    call("edit_warm", edited, True, prefix_length(extended, edited))
    call("edit_cold", edited, False, 0)
    compare("append", "append_warm", "append_cold")
    compare("interior_edit", "edit_warm", "edit_cold")
    state = ("OUTPUT_DIVERGENCE_REVIEW_REQUIRED" if any(not c["output_hash_match"] for c in cases) else
             "GREEDY_MATCH_WITH_REUSE" if all(c["reused_tokens"] for c in cases) else
             "GREEDY_MATCH_REUSE_INCOMPLETE")
    return {"state": state, "edit_position": edit_at, "cases": cases, "rows": rows}


def run(args):
    if not args.dedicated_server:
        raise ValueError("explicit --dedicated-server confirmation required")
    if args.context < 128 or args.output_tokens < 1 or args.timeout <= 0:
        raise ValueError("invalid context, output budget or timeout")
    if args.out.exists():
        raise FileExistsError("new evidence file required")
    base = endpoint(args.url)
    def tokenize(s, special=False):
        return token_ids(post(base, "/tokenize", {"content": s, "add_special": special,
                                                  "parse_special": False}, args.timeout))
    corpus = tokenize(args.corpus.read_text(encoding="utf-8"), True)
    suffix = tokenize("\n\nContinue the preceding material with a technical explanation.\n")
    prompt = make_prompt(corpus, suffix, args.context)
    extension = tokenize("\n\nAdd a concise implementation example and explain its constraints.\n")
    edit_at = len(prompt) * 9 // 10
    alternatives = tokenize(" alternative implementation design correction")
    replacement = next((t for t in alternatives if t != prompt[edit_at]), None)
    if replacement is None or len(prompt) + len(extension) + args.output_tokens >= args.context_window:
        raise ValueError("edit stimulus or context window insufficient")
    settings = {"temperature": 0.0, "seed": 42, "top_k": 1, "top_p": 1.0, "min_p": 0.0,
                "repeat_penalty": 1.0, "presence_penalty": 0.0, "frequency_penalty": 0.0,
                "ignore_eos": True, "n_cache_reuse": 0, "stream": False, "return_tokens": True,
                "id_slot": 0, "n_predict": args.output_tokens}
    def request(tokens, cache):
        start = time.monotonic()
        result = post(base, "/completion", dict(settings, prompt=tokens, cache_prompt=cache), args.timeout)
        return result, time.monotonic() - start
    report = execute(prompt, extension, replacement, args.output_tokens, args.mtp, request)
    report.update(schema=1, mode="raw_completion_cache_smoke", engine_identity_declared=args.engine_identity,
                  model_identity_declared=args.model_identity, mtp_mode_declared=args.mtp,
                  context_window_declared=args.context_window, sampling_requested=settings,
                  limitations=["Dedicated single-slot server required; effective settings need log review",
                               "Counters and hashes are limited greedy evidence, not tensor/KV equivalence",
                               "Checkpoint fallback may legitimately reprocess tokens; no reuse is not correctness failure",
                               "Synthetic token edit is not an Unsloth compaction or full coding-task test",
                               "No model/server changes or GPU release claim"])
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")
    print(report["state"])
    return 2 if report["state"] == "OUTPUT_DIVERGENCE_REVIEW_REQUIRED" else 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", default="http://127.0.0.1:19081")
    p.add_argument("--dedicated-server", action="store_true")
    p.add_argument("--corpus", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--engine-identity", required=True)
    p.add_argument("--model-identity", required=True)
    p.add_argument("--mtp", choices=("off", "fixed1", "fixed2", "fixed3", "fixed4"), required=True)
    p.add_argument("--context", type=int, default=8192)
    p.add_argument("--context-window", type=int, default=262144)
    p.add_argument("--output-tokens", type=int, default=64)
    p.add_argument("--timeout", type=float, default=1800)
    raise SystemExit(run(p.parse_args()))


if __name__ == "__main__":
    main()
