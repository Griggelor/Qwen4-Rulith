"""Shape estimates and aggregate historical counters. No device timings generated."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'analysis41'))
from budget41 import muse


def masks(context, rows, local=0, copies=2):
    # F16 dense. Proposed metadata has one int32 per key and query, per mask.
    sizes = [context] + ([local] if local else [])
    dense = copies * sum(sizes) * rows * 2
    compact = copies * sum(keys+rows for keys in sizes) * 4
    return dense / 2**20, compact / 2**20


def plan():
    for model, rows, local, observed in [
        ("Muse",2048,4096,2375.71), ("Muse",4096,6144,4784.42),
        ("Muse",8192,10240,9396.84), ("Nano",2048,0,2227.13), ("Nano",8192,0,8604.52)
    ]:
        dense, compact = masks(262144, rows, local)
        print(model, rows, "dense MiB", dense, "percent of reserve", round(100*dense/observed,2),
              "metadata MiB", compact, "remainder MiB", round(observed-dense,2))
    print("Nano residual columns", [(r,3072*r) for r in (2048,4096,7359,8192)])
    for name,rows,us in [("A01",2048,4772118), ("A02",8192,20313803),
                         ("A05",2048,6743020), ("A12",4096,9815731), ("A15",2048,6536943)]:
        print(name, "first single-pass window tok/s", round(rows*1e6/us,2))
    print("A12 target graph input_us sum",sum([43827,55080,3068,122]))
    print("A12 fraction of prefill for gather",53562 / 21944000)
    print("A15 target graph input_us sum",sum([5561,6417,5465,2100]))
    print("Muse projected GFLOP-equivalent per token",sum(muse(8806)))
    print("Muse 1000 tok/s work vs ideal fraction",sum(muse(8806))/59.392)
    print("Muse projected fully resident FFN expansion GiB",3*52*6656*19968*2/2**30)
    for goal in [30,40,45]:
        print("Muse", goal, "tok/s at 96.08 ms needs", goal*.09608, "tokens/round")
    tokens = sum([871,579,334,444,721]) - 5
    rounds = sum([449,192,93,204,356])
    print("A12 mean yield and required ms at 40 tok/s",tokens/rounds,tokens/rounds*25)


if __name__ == "__main__":
    plan()
