"""Run after staging Test30 and extracting the controller and sampler like CI.
Pass a fixed-width log and the folder containing adaptive.inc, clone.inc and sampler.inc.
This sensitivity study knows neither true alternate-width costs nor token order.
"""
from pathlib import Path
import argparse, shutil, tempfile, subprocess
from summary import measure
here=Path(__file__).parent
parser=argparse.ArgumentParser()
parser.add_argument("log",type=Path)
parser.add_argument("includes",type=Path)
args=parser.parse_args()
rows,hits=measure(args.log)
top=len(hits[0])
data="".join(" ".join(map(str,[int(r['verifies']),*h,r['gen_ms']*1000/r['verifies']]))+"\n" for r,h in zip(rows,hits))
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)
    test=here.parent/"test30_rate"
    (dest/"harness.inc").write_text((test/"test.cpp").read_text().split("static void adaptive()")[0])
    exe=dest/"sim.exe"
    subprocess.run([shutil.which("g++") or "clang++","-O2","-std=c++17","-I",str(dest),"-I",str(test),"-I",str(args.includes),
                    str(here/"simulate.cpp"),"-o",str(exe)],check=True)
    print("depth ratio Test29 Test30 fixed1 fixed2 [fixed3]",flush=True)
    for ratio in ([.70,.75,.80,.85,.90] if top==2 else [.80,.85,.88,.90,.95]):
        subprocess.run([str(exe),str(top),str(ratio)],input=data,text=True,check=True)
