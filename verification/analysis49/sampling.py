"""Distribution check against the actual staged selection and residual logic."""
from pathlib import Path
import tempfile,subprocess,sys
src=Path(sys.argv[1]).resolve()
source=(src/'common/sampling.cpp').read_text(encoding='utf-8')
preamble=r"""
#include "llama.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>
"""
def extract(signature):
    start=source.index(signature)
    return source[start:source.index('\n}',start)+2]+'\n'
code=preamble+''.join(extract(s) for s in ('static size_t spec_draw(', 'static double spec_q_of(', 'static size_t spec_select('))
code+=r"""
int main() {
    std::mt19937 rng(8743);
    std::vector<double> w;
    llama_token_data data[]={{3,0,.625f},{5,0,.25f},{8,0,.125f}};
    llama_token_data_array p{data,3,-1,false};
    std::vector<llama_token_data> cases[]={
        {}, {}, {}, {{3,0,.625f},{5,0,.25f},{8,0,.125f}},
        {{3,0,.125f},{5,0,.625f},{8,0,.25f}},{{99,0,1.0f}},{{8,0,1.0f}}};
    for (int c=0;c<7;c++) {
        const auto &q=cases[c];
        std::vector<double> weights;
        for(auto t:q) weights.push_back(t.p);
        int hist[3]{},keep=0;
        constexpr int rounds=200000;
        for(int i=0;i<rounds;i++) {
            const int x=c==0 ? -1 : c==1 ? 3 : c==2 ? 99 : q[spec_draw(weights,rng)].id;
            bool stop=false;
            const size_t j=spec_select(p,c==0?nullptr:&q,x,rng,w,&stop);
            assert(j<3);
            ++hist[j];
            if(!stop){assert(x==data[j].id);++keep;}
            if((c==1 || c==2) && stop) assert(data[j].id!=x);
        }
        double expected[]={0,.625,0,1,.5,0,.125};
        assert(std::abs(double(keep)/rounds-expected[c])<.006);
        for(int j=0;j<3;j++)
            assert(std::abs(double(hist[j])/rounds-data[j].p)<.006);
        std::printf("PASS sampler case=%d observations=%d kept=%d counts=%d,%d,%d\n",
                    c,rounds,keep,hist[0],hist[1],hist[2]);
    }
}
"""
with tempfile.TemporaryDirectory() as d:
    unit=Path(d)/'sampling.cpp'
    unit.write_text(code)
    exe=unit.with_suffix('')
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined',
                    '-fno-sanitize-recover=all','-I'+str(src/'include'),'-I'+str(src/'ggml/include'),
                    str(unit),'-o',str(exe)],check=True)
    subprocess.run([exe],check=True)
