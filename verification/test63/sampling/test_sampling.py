#!/usr/bin/env python3
"""Compile four exact function definitions from a staged engine, then run CPU checks."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SIGNATURES = (
    'static size_t spec_draw(',
    'static double spec_q_of(',
    'llama_token common_sampler_spec_draw_q(',
    'static size_t spec_select(',
)


def extract(source, signature):
    if source.count(signature) != 1:
        raise ValueError(f'expected exactly one definition: {signature}')
    start = source.index(signature)
    opening = source.index('{', start)
    depth = 0
    for pos in range(opening, len(source)):
        char = source[pos]
        if char == '{':
            depth += 1
        elif char == '}':
            depth -= 1
            if not depth:
                return source[start:pos + 1]
    raise ValueError(f'unclosed function: {signature}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('engine', type=Path, help='engine root containing common/sampling.cpp')
    parser.add_argument('--cxx', default=os.environ.get('CXX', 'c++'))
    args = parser.parse_args()
    source_path = args.engine / 'common' / 'sampling.cpp'
    data = source_path.read_bytes()
    source = data.decode('utf-8')
    definitions = '\n\n'.join(extract(source, sig) for sig in SIGNATURES)
    template = (HERE / 'harness.cpp.in').read_text(encoding='utf-8')
    if template.count('/* EXTRACTED_SOURCE */') != 1:
        raise ValueError('bad harness marker')
    generated = template.replace('/* EXTRACTED_SOURCE */', definitions)
    print('sampling.cpp sha256:', hashlib.sha256(data).hexdigest(), flush=True)
    print('extracted functions:', ', '.join(SIGNATURES), flush=True)
    with tempfile.TemporaryDirectory(prefix='sampling63-', dir=HERE) as tmp:
        tmp = Path(tmp)
        test = tmp / 'test.cpp'
        exe = tmp / ('test.exe' if os.name == 'nt' else 'test')
        test.write_bytes(generated.encode('utf-8'))
        subprocess.run([args.cxx, '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
                        str(test), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    main()
