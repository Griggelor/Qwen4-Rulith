#include "tools/server/server-common.h"
#include <cassert>
#include <cstdio>


mtmd::input_chunk_ptr make_chunk55(bool audio,const char * id);
bool placeholder55(const mtmd_input_chunk * c);
int main() {
    auto pic=make_chunk55(false,"picture-a"),sound=make_chunk55(true,"sound-a");
    server_tokens live,cache,next;
    live.has_mtmd=cache.has_mtmd=next.has_mtmd=true;
    for (auto * c:{pic.get(),sound.get()}) {
        assert(!placeholder55(c));
        live.push_back(c);
        cache.push_back_placeholder(c);
    }
    assert(placeholder55(cache.find_chunk(0).get()) && placeholder55(cache.find_chunk(6).get()));
    assert(live.size()==10 && live.get_common_prefix(cache)==10);
    assert(cache.media55(0)==0 && cache.media55(6)==q4r55::image);
    assert(cache.media55(10)==(q4r55::image|q4r55::audio));
    auto route=[&](const server_tokens & prompt,bool mtp=false) {
        const auto n=cache.get_common_prefix(prompt);
        return q4r55::decide(true,true,false,!mtp,prompt.media55(prompt.size()),cache.media55(n),false);
    };
    live.push_back(103);
    assert(route(live).reused==3 && !route(live).text && route(live).suspend);
    assert(!route(live,true).suspend && !route(live,true).text);
    next.push_back(45);
    assert(route(next).text && !route(next).suspend && route(next).reused==0);
    cache.keep_first(6);
    assert(route(live).reused==1);
    pic=make_chunk55(false,"picture-b");
    next.keep_first(0);
    next.push_back(pic.get());
    assert(!route(next).text && route(next).suspend && route(next).reused==0);
    next.keep_first(0);
    next.push_back(sound.get());
    assert(route(next).incoming==2 && !route(next).text && route(next).suspend);
    cache.keep_first(0);
    next.keep_first(0);
    next.push_back(61);
    assert(!cache.media55(10) && route(next).text && !route(next).suspend);
    std::puts("PASS actual server_tokens, MTMD image/audio, serialized placeholders, prefix truncation and text recovery");
}
