"""Compile the same verifier against a deterministic sampler-shaped CPU oracle."""
from pathlib import Path
import tempfile,subprocess
here=Path(__file__).resolve().parent
stub=r'''
#include <algorithm>
#include <array>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <random>
#include <vector>
#include <utility>
using llama_token=int32_t;
struct llama_token_data { int32_t id;float logit,p; };
struct llama_token_data_array { llama_token_data* data;size_t size;int64_t selected;bool sorted; };
struct llama_sampler {
    const char* names[3]={"top-k","dist",""}; int n=2; int at=-1;
    std::mt19937 rng{17};
};
using common_sampler=llama_sampler;
struct llama_context { int ids[10]={14,20,3,44,55,26,17,85,92,8};int count=10;bool probs=false;int token=-1; };
#define LLAMA_TOKEN_NULL -1
#define GGML_ASSERT(x) assert(x)
static bool llama_get_sampled_probs_ith(llama_context * c,int){ return c->probs; }
static int llama_get_sampled_token_ith(llama_context * c,int){ return c->token; }
static const int *llama_get_sampled_candidates_ith(llama_context * c,int){return c->ids;}
static int llama_get_sampled_candidates_count_ith(llama_context * c,int){return c->count;}
static llama_sampler * common_sampler_get(llama_sampler *s){return s;}
static int llama_sampler_chain_n(llama_sampler *s){return s->n;}
static llama_sampler * llama_sampler_chain_get(llama_sampler *s,int i){assert(i>=0&&i<s->n);s->at=i;return s;}
static const char* llama_sampler_name(llama_sampler *s){return s->names[s->at];}
static void llama_sampler_apply(llama_sampler *s,llama_token_data_array *r) {
    if(!r->sorted) {
        if(s->n==3)for(size_t i=0;i<r->size;++i)if(r->data[i].id==14)r->data[i].logit=-INFINITY;
        std::partial_sort(r->data,r->data+10,r->data+r->size,[](auto x,auto y){return x.logit>y.logit;});
        r->sorted=true;
        r->size=10;
    }
    float total=0;
    for(int j=0;j<10;++j)total+=(r->data[j].p=std::exp(r->data[j].logit-r->data[0].logit));
    for(int j=0;j<10;++j)r->data[j].p/=total;
    r->selected=s->rng()%10;
}
'''
tests=r'''
static void check(const float *x,int n) {
    llama_token_data top[10]{};
    bool valid=q4r_d269::rank(x,n,top);
    if(n<11){assert(!valid);return;}
    std::vector<std::pair<float,int>> order;
    for(int i=0;i<n;++i){
        uint32_t bits;std::memcpy(&bits,x+i,4);
        if((bits&0x7f800000u)==0x7f800000u){assert(!valid);return;}
        order.emplace_back(x[i],i);
    }
    std::partial_sort(order.begin(),order.begin()+11,order.end(),std::greater<>());
    bool ref=true;
    for(int i=0;i<10;++i)ref&=order[i].first>order[i+1].first;
    assert(valid==ref);
    if(valid)for(int j=0;j<10;++j) {
        assert(order[j].second==top[j].id&&top[j].p==0.f);
        assert(!std::memcmp(&top[j].logit,&order[j].first,4));
    }
}
int main() {
    using namespace q4r_d269;
    unsetenv("Q4R_TEST69");unsetenv("Q4R_D269");
    assert(!mode());setenv("Q4R_D269","1",1);assert(mode()==1);
    setenv("Q4R_D269","check",1);assert(mode()==2);
    for(const char *k:{"Q4R_TEST69","Q4R_TEST68","Q4R_MTP29","Q4R_PROFILE","STRIX_FAST_SAMPLE_CHECK",
                    "STRIX_FAST_SAMPLE","Q4R_EXPERIMENTAL_MTP2_DEFER_HROW"}){
        setenv(k,"0",1);assert(!mode());unsetenv(k);
    }
    std::mt19937 rng(6842);
    std::vector<float> x(262147);
    for(int i=0;i<2048;++i) {
        const int n=i<512 ? i : int(rng()%2048);
        for(int j=0;j<n;++j)x[j]=float(int(rng()%(i%2?24:10000000))-100);
        check(x.data(),n);
    }
    for(int i=0;i<262147;++i)x[i]=float(i-1000);
    check(x.data()+1,262144);
    std::reverse(x.begin(),x.end());check(x.data(),262144);
    for(uint32_t bits:{0x7f800000u,0xff800000u,0x7fc00000u,0xff800001u}){
        for(int i=0;i<99;++i) {
            float old=x[i];std::memcpy(&x[i],&bits,4);check(x.data(),99);x[i]=old;
        }
        float old=x[262143];std::memcpy(&x[262143],&bits,4);check(x.data(),262144);x[262143]=old;
    }
    for(int i=0;i<10;++i){
        float old=x[i];x[i]=x[i+1];check(x.data(),262144);x[i]=old;
    }
    float zeros[]={9,8,7,6,5,4,3,2,1,-0.f,+0.f,-2};check(zeros,12);
    llama_context ctx;
    for(bool backend:{false,true})for(bool bias:{false,true}) {
        llama_sampler sm;
        if(bias) {sm.names[0]="logit-bias";sm.names[1]="top-k";sm.names[2]="dist";sm.n=3;}
        llama_sampler oracle=sm;
        int n=backend?10:262144;
        for(int j=0;j<24;++j) {
            std::shuffle(x.begin(),x.end(),rng);
            if(backend)x[0]=x[3];
            row r;r.prepare(&sm,&ctx,0,x.data(),n,backend);
            if(bias&&!backend) {assert(r.route==full);continue;}
            assert(r.route==(backend?compact:raw));
            std::vector<llama_token_data> input;
            for(int i=0;i<n;++i)input.push_back({backend?ctx.ids[i]:i,x[i],0});
            llama_token_data_array ref{input.data(),size_t(n),-1,false};
            llama_sampler_apply(&oracle,&ref);
            r.apply(&sm);
            assert(r.matches(&ref,input[ref.selected].id)&&sm.rng==oracle.rng);
            ref.data[0].id=-1;assert(!r.matches(&ref,input[ref.selected].id));
            r.report(2,true);
        }
    }
    llama_sampler sm;
    auto fallback=[&](){row r;r.prepare(&sm,&ctx,0,x.data(),10,true);assert(r.route==full);};
    ctx.count=9;fallback();ctx.count=10;
    ctx.probs=true;fallback();ctx.probs=false;
    ctx.token=23;fallback();ctx.token=-1;
    sm.names[0]="penalties";fallback();
    std::puts("PASS69 D2 2048 row lengths, 400 exceptional locations, ten ties, compact and raw replay, vetoes");
}
'''
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'test.cpp'
    p.write_text(stub+(here/'d269.inc').read_text()+'\n'+tests)
    out=p.with_suffix('')
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2','-fsanitize=undefined',
                    '-fno-sanitize-recover=all',p,'-o',out],check=True)
    subprocess.run([out],check=True)
