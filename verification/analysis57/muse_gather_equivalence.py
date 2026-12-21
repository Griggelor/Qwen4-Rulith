#!/usr/bin/env python3
"""Compile the actual Muse gather loop and compare it byte-for-byte to Test56."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2] if (Path(__file__).resolve().parents[2]/"engine").is_dir() else Path(__file__).resolve().parents[3]
source = (root / 'engine/common/speculative.cpp').read_text()
start = source.index('                    // Hoist row offsets and strides')
end = source.index('\n                } else {', start)
loop = source[start:end]
program = r'''
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <random>
#include <vector>
int main() {
 std::mt19937 rng(57);
 for (int n_embd_tgt : {1, 7, 64, 257, 2048})
  for (int first : {0, 1, 9})
   for (int n_chunk : {1, 2, 17, 128}) {
    int n_embd_enc = 5 * n_embd_tgt, offset = first, seq_id = 0;
    int i_batch_beg[1] = {0};
    std::vector<std::vector<float>> layers(5, std::vector<float>((first+n_chunk)*n_embd_tgt));
    const float *q4r_feature_rows[5];
    for (int k=0;k<5;++k) {
     for (float &f : layers[k]) { uint32_t bits=rng(); std::memcpy(&f,&bits,4); }
     q4r_feature_rows[k]=layers[k].data();
    }
    std::vector<float> actual((size_t)n_chunk*n_embd_enc), expected(actual.size());
    float *feature_data=actual.data();
    for (int i=0;i<n_chunk;++i) for (int k=0;k<5;++k)
     std::memcpy(expected.data()+(size_t)i*n_embd_enc+(size_t)k*n_embd_tgt,
       q4r_feature_rows[k]+(size_t)(first+i)*n_embd_tgt, (size_t)n_embd_tgt*sizeof(float));
''' + loop + r'''
    if (std::memcmp(actual.data(),expected.data(),actual.size()*sizeof(float))) return 1;
   }
}
'''
with tempfile.TemporaryDirectory(prefix='muse57-', dir=root / 'tmp/muse57') as tmp:
    cpp = Path(tmp) / 'test.cpp'
    exe = Path(tmp) / 'test'
    cpp.write_text(program)
    subprocess.run(['c++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror', str(cpp), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print('Muse57 actual gather loop matches Test56 byte-for-byte across widths, offsets and chunk sizes')
