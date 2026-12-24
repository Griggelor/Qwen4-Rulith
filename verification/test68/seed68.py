"""One reproducible CPU microbenchmark. Same synthetic stream and original FNV lookup."""
from pathlib import Path
import tempfile,subprocess,sys
import host68
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test67'))
import mix67
prior=mix67.dictionary((here.parent/'test66/dictionary66.h').read_text())+(here.parent/'test66/request66.h').read_text().replace('#include "dictionary66.h"','')
new=host68.dictionary(prior)
driver=r"""
#include <cassert>
#include <chrono>
#include <vector>
#include <random>
#include <algorithm>
#include <initializer_list>
using clock68=std::chrono::steady_clock;
static auto stamp(){
    return std::chrono::duration_cast<std::chrono::microseconds>(clock68::now().time_since_epoch()).count();
}
template<class T> void compare(T &r,const std::vector<int>&prompt,long long &result){
    r.on=true;
    const auto t=stamp();
    r.commit(prompt,17,false,[](int i){return i>=0;},stamp);
    result=stamp()-t;
}
int main(){
    std::mt19937 rng(68);
    for(auto count: {4096,131072,262144}){
        std::vector<int> prompt(count);
        for(int i=0;i<count;++i) prompt[i]=i%1997==0 ? -1 : (i%37<14 ? (i%37) : int(rng()%65536));
        long long baseline[16],trial[16];
        for (int j=0;j<16;++j){
            q4r67orig::request ref;
            q4r66::request next;
            next.index.enabled68=true;
            auto a=[&](){compare(ref,prompt,baseline[j]);};
            auto b=[&](){compare(next,prompt,trial[j]);};
            if(j%2){b();a();} else {a();b();}
            assert(ref.index.tokens==next.index.tokens && ref.index.cuts==next.index.cuts);
            for(int i=0;i<512;++i){
                const int v=prompt[count/2+i];
                ref.index.push(v);next.index.push(v);
                int32_t x[7]={},y[7]={};
                const int n=ref.index.predict(x,5);
                assert(n==next.index.predict(y,5) && ref.index.match==next.index.match);
                for(int k=0;k<n;++k) assert(x[k]==y[k]);
            }
        }
        auto median=[](long long *a){std::sort(a+2,a+16);return (a[8]+a[9])/2.;};
        std::printf("rows=%d paired=14 Test67_us=%.1f Test68_us=%.1f\n",count,median(baseline),median(trial));
    }
}
"""
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'seed68.cpp'
    p.write_text('#include <cstdio>\n'+(prior.replace('q4r66','q4r67orig')+'\n'+new).replace('#pragma once','')+driver)
    exe=p.with_suffix('')
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O3',p,'-o',exe],check=True)
    subprocess.run([exe],check=True)
