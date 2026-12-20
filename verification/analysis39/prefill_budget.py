"""Arithmetic model, not device timing. All rates count a multiply-add as two."""
import argparse
import math


def slots(length, window):
    """Causal query-key pairs, including each query's current position."""
    prefix = min(window, length)
    return prefix * (prefix + 1) // 2 + (length - prefix) * prefix


def routing(n):
    # Independent tokens, ten distinct experts chosen uniformly per token.
    # Marginal for one expert. No independence between experts is required.
    p = 10 / 512
    probs = [(1 - p) ** n]
    for k in range(n):
        probs.append(probs[-1] * (n - k) / (k + 1) * p / (1 - p))
    mean = n * p
    assert math.isclose(sum(probs), 1)
    assert math.isclose(sum(k * v for k, v in enumerate(probs)), mean)
    utilization = []
    for width in (16, 32, 48, 64, 96, 128):
        padded = sum(math.ceil(k / width) * width * v for k, v in enumerate(probs))
        utilization.append(f"J{width}={mean / padded:.1%}")
    print(f"rows={n:4} mean={mean:2.0f}", *utilization)


def report(clock, lengths):
    # Radeon 8060S. 20 WGP, 1024 FP16 or IU8 ops per WGP per cycle.
    rate = 20 * 1024 * clock / 1000  # TOPS for clock in GHz
    ffn = 52 * 3 * 6656 * 19968
    linear = 2 * (ffn + 52 * 6656 * (3 * 4096 + 512)) / 1e9
    print(f"FP16/IU8 {rate:.3f} TOPS, Muse full projections {linear:.3f} GOP/token")
    print("length  attention_GOP/token  total_GOP/token  ideal_tok/s  load_at_1000  load_at_2000")
    for n in lengths:
        # QK and PV. 13 full layers, 39 with a 2048-position window.
        pairs = 13 * slots(n, n) + 39 * slots(n, 2048)
        attn = 4 * (32 * 128) * pairs / n / 1e9
        total = linear + attn
        print(f"{n:6}  {attn:19.3f}  {total:15.3f}  {rate*1000/total:11.1f}"
              f"  {total/rate:12.1%}  {2*total/rate:12.1%}")
    for goal in (1000, 2000):
        batch_ms = 2048 * 1000 / goal
        print(f"{goal} tok/s: {batch_ms:.1f} ms/2048, {batch_ms/52:.2f} ms/layer,"
              f" {batch_ms/156:.2f} ms/FFN GEMM if all other work free")
    for width, steps in ((128, 3), (64, 1)):
        out = 2048 * 24 * steps * width * 4 / 2**20
        state = 32 * 24 * 128 * width * 4 / 2**20
        print(f"Nano V={width} output={out:.0f} MiB/layer, state={state:.0f} MiB/32 layers")
    # Full-layer shape estimate. Excludes head, recurrent math, DSA search and attention.
    gdp = 32 * 3072 * (3072 + 9216 + 4608 + 1536 + 24 + 72 + 1536)
    dsa = 8 * 3072 * (4096 + 256 + 256 + 4096 + 512 + 128 + 4)
    dense = 4 * 2 * 3072 * 12288
    shared = 28 * 3072 * (2 * 4096 + 512 + 2 * 768)
    routed = 28 * 10 * 2 * 768 * 4096
    total = gdp + dsa + dense + shared + routed
    print(f"Nano projections {2*total/1e9:.3f} GOP/token, GDP={gdp/total:.1%},"
          f" DSA={dsa/total:.1%}, dense={dense/total:.1%},"
          f" shared+router+latent={shared/total:.1%}, routed={routed/total:.1%}")
    for n in (512, 1024, 2048, 4096):
        routing(n)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ghz", type=float, default=2.9)
    parser.add_argument("lengths", nargs="*", type=int, default=[2048, 11335, 16124, 32768])
    args = parser.parse_args()
    if not (0 < args.ghz <= 2.9) or min(args.lengths) <= 0:
        parser.error("Use a positive clock up to 2.9 GHz and positive prompt lengths.")
    for w in (1, 4, 2048):
        for size in (1, 4, 5, 2047, 2048, 2049):
            assert slots(size, w) == sum(min(i + 1, w) for i in range(size))
    report(args.ghz, args.lengths)
