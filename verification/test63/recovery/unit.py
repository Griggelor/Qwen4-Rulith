"""Compile the guard directly from the shipped patch and check prefix/state invariants."""
from pathlib import Path
import os, subprocess, tempfile
text=Path(__file__).with_name('recovery.patch').read_text(encoding='utf8')
delta='\n'.join(x[1:] for x in text.splitlines() if x.startswith('+') and not x.startswith('+++'))
guard=delta[delta.index('    bool guard63r2'):delta.index('    guard63r2 =')].rstrip()
assert guard.endswith('}') and 'void pause63r2' in guard
test=r"""
#include <cassert>
#include <cstdint>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>
#include <limits>
using Q=std::vector<std::vector<float>>;
struct Sample {Q *q;};
struct common_speculative_draft_params {
    bool drafting;
    std::vector<int> *result;
    Sample *sample;
    Q *result_q;
    int pos0;
};
struct Guard {
    std::vector<std::vector<float>> pending_h{{1,2,3}};
    std::vector<int> pending_pos{8};
@GUARD@
};
int main(){
    const float nan=std::numeric_limits<float>::quiet_NaN(), inf=std::numeric_limits<float>::infinity();
    auto check=[](std::vector<float> x,bool sorted,const char* want){
        const auto err=Guard::invalid63r2(x.size(),[&](size_t i){return x.at(i);},sorted);
        if(want) {assert(err && !std::strcmp(want,err));} else assert(!err);
    };
    check({},true,"empty");
    check({nan,0},false,"nan");
    check({0,nan},true,"nan");
    check({inf},false,"positive_inf");
    check({-inf,-inf},false,"all_masked");
    check({-inf,1},true,"leading_negative_inf");
    check({-inf,1},false,nullptr);
    check({3,2,-inf},true,nullptr);
    check({-2},true,nullptr);
    for(int count:{0,1,2}) for(int mode:{0,1,2}){
        Guard g;
        Q q(count ? count : 1, {0.25f,0.75f});
        Sample s{&q};
        std::vector<int> tokens(count,33);
        common_speculative_draft_params dp{true,&tokens,mode==1?&s:nullptr,mode==2?&q:nullptr,9};
        const auto keep=q;
        g.pause63r2(dp,"nan","unit",10);
        assert(g.paused63r2 && dp.drafting==(count>0));
        assert(tokens==std::vector<int>(count,33));
        if(count || !mode) {assert(q==keep);} else assert(q.empty());
    }
    puts("PASS guard special values and nine prefix cases");
}
"""
with tempfile.TemporaryDirectory() as d:
    src=Path(d)/'unit.cpp'
    exe=Path(d)/'unit.exe'
    src.write_text(test.replace('@GUARD@',guard),encoding='utf8')
    args=['clang++','-std=c++17','-O2'] if os.name=='nt' else ['c++','-std=c++17','-O2','-Wall','-Wextra','-fsanitize=undefined','-fno-sanitize-recover=all']
    subprocess.run(args+[str(src),'-o',str(exe)],check=True)
    subprocess.run([exe],check=True)
