"""Independent index and permutation checks, including asynchronous launch padding."""
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT / 'research/test40'))
import packed

class Packed(unittest.TestCase):
    def test_device_row_formula_as_cpp(self):
        code='#include <cstdint>\n#include <cassert>\n#define __global__\nstruct dim { int x; } blockIdx,blockDim,threadIdx;\n'
        code+=packed.IOTA+r'''
int main(){
    int32_t rows[20609];
    blockDim.x=256;
    for(int count=5120;count<=20480;count*=2) {
        for(auto & r:rows)r=-5;
        for(blockIdx.x=0;blockIdx.x<(count+127+255)/256;blockIdx.x++)
            for(threadIdx.x=0;threadIdx.x<256;threadIdx.x++)q4r40_identity_rows(rows,count);
        for(int i=0;i<20609;i++)assert(rows[i]==(i<count ? i : i<count+127 ? 0 : -5));
    }
}
'''
        with tempfile.TemporaryDirectory() as d:
            cpp=Path(d)/'index.cpp'
            exe=Path(d)/'index.exe'
            cpp.write_text(code,encoding='utf-8')
            subprocess.run([os.environ.get('CXX','c++'),'-O2','-std=c++17',str(cpp),'-o',str(exe)],check=True)
            subprocess.run([str(exe)],check=True)

    def test_closed_activation_permutation(self):
        rng=random.Random(403)
        for n in (512,1024,2048):
            for pool in (10,16,128,512):
                # Ten distinct expert picks, including ties on expert load.
                ids=[e for _ in range(n) for e in rng.sample(range(pool),10)]
                x=[rng.uniform(-20,20) for _ in range(n)]
                w1=[rng.uniform(-2,2) for _ in range(512)]
                w2=[rng.uniform(-2,2) for _ in range(512)]
                def activate(a):
                    return max(0.,16*math.tanh(a/16))**2
                ref=[w2[e]*activate(x[j//10]*w1[e]) for j,e in enumerate(ids)]
                ordered=sorted(range(len(ids)), key=lambda j:ids[j])
                inverse=[None]*len(ids)
                for z,j in enumerate(ordered): inverse[j]=z
                broadcast=[None]*len(ids)
                for j,z in enumerate(inverse): broadcast[z]=x[j//10]
                intermediate=[activate(broadcast[z]*w1[ids[j]]) for z,j in enumerate(ordered)]
                result=[None]*len(ids)
                for z,j in enumerate(ordered): result[j]=w2[ids[j]]*intermediate[z]
                self.assertEqual(ref,result)

if __name__=='__main__': unittest.main()
