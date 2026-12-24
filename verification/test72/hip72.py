"""Generate exactly the reviewed Nano HIP delta on a verified Test71 tree."""
from pathlib import Path
import hashlib,json
import gdp72,experts72
here=Path(__file__).resolve().parent
pins=json.loads((here.parent/'test71/hip.json').read_bytes())['hip71']

def dispatch(s):
    def edit(a,b):
        nonlocal s
        if s.count(a)!=1: raise ValueError('Test72 timeline drift '+a)
        s=s.replace(a,b)
    edit('"pair_down"};', '"pair_down","gdp72"};')
    edit('unsigned count70[15]={};','constexpr int paths72=int(sizeof(names70)/sizeof(names70[0]));\n            unsigned count70[paths72]={};')
    edit('double raw70[15]={};','double raw70[paths72]={};')
    edit('                ++count70[mark.second];','                GGML_ASSERT(mark.second>=0 && mark.second<paths72);\n                ++count70[mark.second];')
    edit('path<15;++path','path<paths72;++path')
    edit('path<11 ? "Q4R_SAMPLE70" : "Q4R_SAMPLE71"', 'path<11 ? "Q4R_SAMPLE70" : path<15 ? "Q4R_SAMPLE71" : "Q4R_SAMPLE72"')
    return s

def combine(s):
    # Both generators consume the same original pinned unit. No overlay
    # may edit the other side of this boundary, even if its anchors survive.
    boundary='static __global__ void __launch_bounds__(128) q4r70_gdp('
    a,b=s.split(boundary)
    e,f=experts72.mmvq(s).split(boundary)
    g,h=gdp72.transform(s).split(boundary)
    if a!=g or b!=f or a==e or b==h: raise ValueError('overlapping or missing MMVQ change')
    return e+boundary+h

def record(b):
    return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())

def install(src):
    todo={}
    for unit,op in [('ggml-cuda.cu',dispatch),('mmq.cu',experts72.mmq),('mmvq.cu',combine)]:
        path='ggml/src/ggml-cuda/'+unit
        b=(src/path).read_bytes()
        if pins[path]!=record(b): raise ValueError('Test71 HIP source drift '+path)
        out=op(b.decode()).encode()
        if out==b: raise ValueError('missing change '+path)
        todo[path]=out
    for path,b in todo.items():(src/path).write_bytes(b)
    return {path:record(b) for path,b in todo.items()}
