"""Only generate on the exact native Test70 HIP input and checked MMQ header."""
from pathlib import Path
import hashlib,json
import decode71,experts71,prefill71
pins=json.loads((Path(__file__).resolve().parents[1]/'test70/hip.json').read_bytes())['hip70']
after={'ggml-cuda.cu': 'f5f0e5d20e65fadc2b480c3fa855ffb9dae369729a0191dc530841a89f2d76cd', 'mmb.cu': '2e2fe861d76e86af1e7b59684b8beac34b1bc554b127451df33071c96e54cad9', 'mmq.cu': 'a39d2d4ac3d297cd2bbfebc19a0dd70e9073e8c45696adabd1b536d978530975', 'mmvq.cu': '0e843bd43b3d3bdad22aaedbce29571f548fe52c977562c4097fb9ade62f6c91'}

def install(src):
    experts71.verify_header(src)
    todo={}
    for unit,op in [('ggml-cuda.cu',prefill71.dispatch),('mmb.cu',prefill71.mmb),('mmq.cu',experts71.transform),('mmvq.cu',decode71.transform)]:
        path='ggml/src/ggml-cuda/'+unit
        b=(src/path).read_bytes()
        if pins[path]!=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()): raise ValueError('Test70 HIP drift '+path)
        out=op(b.decode('utf8')).encode('utf8')
        if hashlib.sha256(out).hexdigest()!=after[unit]: raise ValueError('Test71 output drift '+path)
        todo[path]=out
    for path,b in todo.items():(src/path).write_bytes(b)
    return {path:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()) for path,b in todo.items()}
