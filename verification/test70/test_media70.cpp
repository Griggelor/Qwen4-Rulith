#include <cassert>
#include <cstddef>
#include <cstdint>
#include <vector>
namespace q4r55 { enum kind : unsigned { image=1, audio=2, unknown=4 }; }
constexpr int LLAMA_TOKEN_NULL=-1;
#include "media70.inc"

struct Tokens : std::vector<int> {
    bool has_mtmd=true;
    int offset=0;
    unsigned kind=q4r55::image;
    int64_t pos_next() const { return int64_t(size())+offset; }
    unsigned media55(size_t end) const {
        unsigned mask=0;
        for(size_t j=0;j<end;++j) if(at(j)==LLAMA_TOKEN_NULL) mask|=kind;
        return mask;
    }
};
int main(){
    q4r_media70 m;
    Tokens t,prior;
    t.resize(6001,1);
    prior.resize(2048,1);
    m.bind(t,2048,0);
    assert(t.has_mtmd && prior.has_mtmd && !m.content() && m.ready && !m.tail(prior,2048));
    m.active=true;
    assert(m.tail(prior,2048) && m.observe());
    assert(!m.tail(prior,2049));
    prior.offset=7;
    assert(!m.tail(prior,2048));
    prior.offset=0;
    for(size_t i=511;i<778;++i) t[i]=LLAMA_TOKEN_NULL;
    for(size_t i=2000;i<2410;++i) t[i]=LLAMA_TOKEN_NULL;
    m.bind(t,1024,q4r55::image);
    assert(m.content() && m.ready && m.prefix==267 && m.fresh==410 && m.last==2410);
    assert(!m.tail(prior,2048));
    prior.assign(t.begin(),t.begin()+2410);
    assert(m.tail(prior,2410));
    prior.offset=-1;
    assert(!m.tail(prior,2410));
    m.bind(t,1024,0);
    assert(!m.ready && !m.observe());
    m.bind(t,t.size()+1,0);
    assert(!m.ready && !m.observe());
    t.back()=LLAMA_TOKEN_NULL;
    m.bind(t,0,0);
    assert(m.ready && !m.observe() && m.fresh==678);
    t.kind=q4r55::unknown;
    m.bind(t,0,0);
    assert(!m.ready && !m.observe());
    t.kind=q4r55::audio;
    m.bind(t,0,0);
    assert(!m.ready && !m.observe());
    t.kind=q4r55::image;
    t.front()=-4;
    m.bind(t,0,0);
    assert(!m.ready && !m.observe());
}
