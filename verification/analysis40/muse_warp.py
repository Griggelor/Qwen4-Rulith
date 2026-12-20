"""Run against the complete staged Test40 tree. Host C++20 with _Float16."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

if len(sys.argv) not in (2,3):
    raise SystemExit('Pass staged Test40 engine root and optional C++ compiler')
cuda = Path(sys.argv[1]) / 'ggml/src/ggml-cuda'
quant = (cuda / 'quantize.cu').read_text(encoding='utf-8')
unary = (cuda / 'unary.cuh').read_bytes().replace(b'\r\n',b'\n')
if hashlib.sha256(unary).hexdigest() != 'a6903bb02577a33b79c738e62e425867f9122d1b4981a3b228062b4f978b2858':
    raise ValueError('unexpected unary header')
unary = unary.decode('utf-8')
start = unary.index('__device__ __forceinline__ float ggml_cuda_op_silu_single(')
silu = unary[start:unary.index('\n}',start)+2]
start = quant.index('template <mmq_q8_1_ds_layout ds_layout, bool scatter, bool swiglu = false>')
body = quant[start:quant.index('\n}\n\nvoid quantize_row_q8_1_cuda',start)+2]
with tempfile.TemporaryDirectory() as d:
    src = Path(d) / 'warp.cpp'
    template = Path(__file__).with_suffix('.cpp').read_text(encoding='utf-8')
    src.write_bytes(template.replace('// STAGED_KERNEL',silu+'\n'+body).encode())
    exe = Path(d) / 'check'
    subprocess.run([sys.argv[2] if len(sys.argv)>2 else 'g++','-std=c++20','-O2',
                    '-pthread','-ffp-contract=off','-fno-strict-aliasing',
                    '-fsanitize=undefined,float-cast-overflow','-fno-sanitize-recover=all',
                    str(src),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],timeout=120,check=True)
