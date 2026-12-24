// Exercise the shipping host logic. HIP is simulated, counters and failure paths are real.
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <thread>
using hipStream_t = void *;
enum hipError_t { hipSuccess=0, hipErrorNotReady=600, failure=700 };
static thread_local int calls=0, clears=0;
static thread_local hipError_t outcome=hipSuccess, sticky=hipSuccess;
static int device;
static hipError_t hipStreamQuery(hipStream_t stream) {
    assert(stream==&device);
    ++calls;
    return outcome;
}
static hipError_t hipGetLastError() { ++clears; return sticky; }
static long long ggml_time_us() { return 44; }
#define CUDA_CHECK(x) do { if ((x)!=hipSuccess) throw std::runtime_error("HIP"); } while(0)
#ifndef _WIN32
#define _WIN32
#endif
#define GGML_USE_HIP
#include "replay74.inc"

static void probe(bool active) {
    using namespace q4r74;
    assert(current.eligible()==0);
    for(unsigned n=0;n<10;++n) {
        current={};
        current.add(n);
        assert(!current.eligible());
        current.add(n);
        assert(current.eligible()==(n<=4 ? n : 0));
        current.add(n+1);
        assert(!current.eligible());
        current.add(n);
        assert(!current.eligible());
    }
    auto & c=counts;
    assert(c.replay==0 && calls==0);
    for(int phase=0;phase<=2;++phase) {
        observe(&device,phase,0,nullptr);
        observe(&device,phase,5,nullptr);
    }
    for(int phase=0;phase<=1;++phase) observe(&device,phase,2,nullptr);
    assert(calls==0);
    if(metrics()<0) {
        observe(&device,2,2,nullptr);
        assert(calls==0 && c.replay==0);
        return;
    }
    assert(c.direct==1 && c.captured==1 && c.other==6);
    for(int i=0;i<256;++i) {
        outcome=i%2 ? hipSuccess : hipErrorNotReady;
        sticky=i%4==0 ? hipErrorNotReady : hipSuccess;
        observe(&device,2,1+i%4,&device);
        c.next(&calls,false); // different context
        assert(c.pending==&device);
        if(i%4!=3) c.next(&device,i%2==0);
    }
    observe(&device,0,1,nullptr);
    assert(c.replay==256 && c.d2h==128 && c.sync==64 && c.superseded==64);
    for(auto count:c.by_row) assert(count==64);
    assert(calls==256*int(active) && clears==128*int(active));
    assert(c.ready==128*unsigned(active) && c.busy==c.ready);
    if(active) {
        for(const auto err:{failure,hipErrorNotReady}) {
            outcome=err;
            sticky=failure;
            bool failed=false;
            try { observe(&device,2,3,&device); }
            catch(const std::runtime_error &) { failed=true; }
            assert(failed && c.replay==256);
        }
    }
}
int main(int argc,char **argv) {
    assert(argc==3 && q4r74::metrics()==atoi(argv[1]));
    const bool active=atoi(argv[2])!=0;
    probe(active);
    std::thread second(probe,active);
    second.join();
    assert(q4r74::counts.replay==(q4r74::metrics()<0 ? 0u : 256u));
}
