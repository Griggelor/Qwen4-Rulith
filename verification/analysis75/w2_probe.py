"""Offline Test75 feasibility probe. Does not write any engine or build inputs."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "test71"))
import decode71_test as test
import decode71


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError("unexpected kernel or fixture revision: " + old)
    return s.replace(old, new)


def candidate():
    # Keep both row scales, the same p order and the full FP32 chain.
    k = once(decode71.KERNEL, "int raw[parts][2][vdr];", "")
    k = once(k, """#pragma unroll
                for(int p=0;p<vdr;++p) raw[part][i][p]=get_int_b1(w.qs,iqs+p);""", "")
    k = once(k, "raw[part][i][p]", "get_int_b1(matrix[i*blocks+kb].qs,iqs+p)")
    return k


def trial():
    # Reuse the pinned policies and the independent older loop from the Test71 harness.
    src = (root / "test67/experts67.cuh").read_text(encoding="utf-8")
    src = test.hip69.decode(src + test.experts67.EXPERT)
    old = src[src.index("static bool q4r67_expert_shape("):src.index("#endif")]
    guards = (root / "test67/experts67_check.cuh").read_text(encoding="utf-8")
    old = guards[guards.index("static bool q4r67_trial"):guards.index("static bool q4r67_check")] + old
    driver = once(test.DRIVER, "@OLD@", old)
    driver = once(driver, "@POLICY@", decode71.POLICY)
    driver = once(driver, "@GATE@", decode71.GATE)
    driver = once(driver, "static unsigned scales,dots;", """static unsigned scales,dots;
static unsigned long long loads[2];
static int which;""")
    driver = once(driver, "static int which,output,calls,slot_count;", "static int output,calls,slot_count;")
    driver = once(driver, "assert(idx>=0 && idx<4);", """assert(idx>=0 && idx<4);
    ++loads[which];""")
    # The only live high word in this block belongs to the last hit.
    driver = once(driver, "for(auto &v:out) std::fill", """
        if (down && hits>1) {
            // Column 31 in K block 2, output row 0, expert 1, lane 5.
            // A large finite power of two makes the difference unambiguous.
            w[rows*blocks+2].e=170;
            w[rows*blocks+2].qs[15]=0x70;
            for(int j=0;j<hits;++j) {
                int r=job.slot[j];
                auto &b=a[(r/10)*token+(r%10)*channel+2];
                for(int &q:b.qs) q=0;
                b.qs[7]=(j==hits-1)?0x01000000:0;
                b.ds=1.0f;
            }
        }
        for(auto &v:out) std::fill""")
    driver = once(driver, "run<2,false>(2);run<2,true>(2);", "run<2,true>(2);")
    driver = once(driver, "run<4,false>(3);run<4,true>(3);", "run<4,true>(3);")
    driver = once(driver, "run<4,false>(4);run<4,true>(4);", "run<4,true>(4);")
    driver = once(driver, "assert(dots==before_dots && dots);",
                  """if (dots!=before_dots || !dots) {
                        if (row==0 && hits==2 &&
                            input[0][0][1][5]!=input[1][0][1][5]) {
                            std::fprintf(stderr,"last-hit lane mismatch\\n");
                            std::exit(75);
                        }
                        std::exit(76);
                    }""")
    driver = once(driver, "std::printf(\"PASS71 E1/E2", """std::printf("%llu ",loads[1]);
    std::printf("W2""")
    variants = [decode71.KERNEL, candidate(),
                once(candidate(), "occupied|=lo[j]|hi[j]", "occupied|=lo[0]|hi[0]")]
    counts = []
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "probe.cpp"
        exe = path.with_suffix("")
        for idx, k in enumerate(variants):
            path.write_text(once(driver, "@KERNEL@", k), encoding="utf-8")
            subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
                            "-Wno-unknown-pragmas", "-fsanitize=undefined",
                            "-fno-sanitize-recover=all", str(path), "-o", str(exe)], check=True, timeout=90)
            p = subprocess.run([exe], capture_output=True, text=True, timeout=60)
            if idx == 2:
                if p.returncode != 75 or p.stderr.strip() != "last-hit lane mismatch":
                    raise ValueError("first-hit-only mutant was not detected as expected")
                print("PASS first-hit-only mutant rejected by lane 5")
                continue
            p.check_returncode()
            print(["base", "late"][idx], p.stdout.strip())
            counts.append(int(p.stdout.split()[0]))
    if not 0 < counts[1] < counts[0]:
        raise ValueError("no synthetic word load reduction")


def geometry():
    # Eight Q8 bytes per packed word are non-contiguous (four low, four high).
    groups = [tuple(range(i, i + 4)) + tuple(range(i + 16, i + 20)) for i in range(0, 16, 4)]
    if sorted(x for g in groups for x in g) != list(range(32)):
        raise ValueError("mapping")
    for hits in (1, 2, 4):
        print("hypothetical independent 9% nonzero, hits", hits,
              "live % (1, 4, 8, 16, 32 values)",
              [round(100 * (1 - 0.91 ** (g * hits)), 3) for g in (1, 4, 8, 16, 32)])
    # Same density in each input, different occupancy after combining them.
    for pattern in ((0, 1, 2, 3), (0, 4, 8, 12)):
        print("four live values", pattern, "live words",
              sum(bool(set(g).intersection(pattern)) for g in groups))
    # Illustrative aligned regions only, not hardware transactions or misses.
    for region in (32, 64, 128):
        span = 128 * 17
        for offset in range(region):
            touched = {(offset + i * 17) // region for i in range(128)}
            expected = set(range((offset + span - 17) // region + 1))
            if touched != expected or (offset == 0 and len(touched) != span // region):
                raise ValueError("unexpected gap")
        print("aligned region", region, "all / scales alone", span // region,
              len({i * 17 // region for i in range(128)}))


if __name__ == "__main__":
    geometry()
    trial()
