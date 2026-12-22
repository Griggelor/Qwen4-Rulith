#!/usr/bin/env python3
"""Compile the pinned kernel bodies as scalar host functions and compare with FP64 oracle.
This exercises indexing/math of source, not HIP execution, compiler, or fusion dispatch.
"""
import argparse
import pathlib
import re
import subprocess
import tempfile

p = argparse.ArgumentParser()
p.add_argument('--source', required=True, help='engine ggml/src/ggml-cuda/dsv4-hc.cu')
a = p.parse_args()
s = pathlib.Path(a.source).read_text()

def extract(marker):
    start = s.index(marker)
    opening = s.index('{', start)
    depth = 1
    i = opening + 1
    while depth:
        depth += (s[i] == '{') - (s[i] == '}')
        i += 1
    return s[start:i].replace('__global__', '').replace('#pragma unroll', '')

kernels = '\n'.join(extract(x) for x in (
    'template <bool gated>\nstatic __global__ void dsv4_hc_pre_f32',
    'template <bool has_comb, bool gated>\nstatic __global__ void dsv4_hc_post_f32',
    'static __global__ void hc_post_3'))
base = pathlib.Path(__file__).with_name('harness.cpp').read_text()
with tempfile.TemporaryDirectory(prefix='hc61-') as tmp:
    cpp = pathlib.Path(tmp) / 'probe.cpp'
    exe = pathlib.Path(tmp) / 'probe'
    cpp.write_text(base.replace('// KERNELS', kernels))
    subprocess.run(['c++', '-std=c++17', '-O2', '-ffp-contract=off', str(cpp), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
