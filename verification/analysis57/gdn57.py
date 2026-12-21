#!/usr/bin/env python3
"""Offline CPU regression for the actual lazy gated-delta-net kernel.

Usage: python3 work57/verification/analysis57/gdn57.py [engine-directory]
Requires a Linux C++17 compiler with UBSan support; no model or network needed.
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
engine = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root / "engine"
if len(sys.argv) == 1 and not engine.exists():
    engine = root.parent / "engine"  # Local staging layout.
source = (engine / "ggml/src/ggml-cpu/ops.cpp").read_text()
name = "static void ggml_compute_forward_gated_delta_net_lazy_one_chunk("
start = source.index(name)
opening = source.index("{", start)
level = 1
end = opening + 1
while level:
    if source[end] == "{":
        level += 1
    elif source[end] == "}":
        level -= 1
    end += 1
kernel = source[start:end]

preamble = r'''
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
#include <cstdio>
#define GGML_ASSERT(x) assert(x)
#define CACHE_LINE_SIZE_F32 16
struct ggml_tensor { int64_t ne[4]={1,1,1,1}; size_t nb[4]={}; void * data=nullptr; ggml_tensor * src[8]={}; int32_t op[5]={}; };
struct ggml_compute_params { void * wdata; int ith; };
static int32_t ggml_get_op_params_i32(ggml_tensor *t,int i) {return t->op[i];}
static int64_t ggml_nelements(ggml_tensor *t) {return t->ne[0]*t->ne[1]*t->ne[2]*t->ne[3];}
'''
test = r'''
struct Guard {
    static constexpr float marker = 1234567.0f;
    std::vector<float> a;
    explicit Guard(int n):a(n+2, marker) {}
    float * data() { return a.data()+1; }
    void check() const { assert(a.front()==marker && a.back()==marker); }
};
static void eq(float a,float b) { assert(std::fabs(a-b)<2e-5f); }
static void shape(ggml_tensor & t, float * p, int n0,int n1,int n2,int n3) {
    t.data=p; t.ne[0]=n0;t.ne[1]=n1;t.ne[2]=n2;t.ne[3]=n3;
    t.nb[0]=sizeof(float); for(int i=1;i<4;i++) t.nb[i]=t.nb[i-1]*t.ne[i-1];
}
int main() {
    constexpr int S=2,H=2,HK=1,D=S*S*H,R=H*S+HK*S+H,NREC=8,T=2;
    Guard state(2*D), records(NREC*R), out(T*H*S), work(S+S*S+CACHE_LINE_SIZE_F32);
    Guard q(S*HK*T), k(S*HK*T), v(S*H*T), g(H*T), beta(H*T);
    for(int i=0;i<2*D;i++) state.data()[i]=0.03f*(i+1);
    for(int i=0;i<NREC*R;i++) records.data()[i]=0.01f*(i+1);
    for(int i=0;i<S*HK*T;i++) {q.data()[i]=0.11f*(i+1); k.data()[i]=0.07f*(i+1);}
    for(int i=0;i<S*H*T;i++) v.data()[i]=0.09f*(i+1);
    for(int i=0;i<H*T;i++) {g.data()[i]=-0.08f*(i+1); beta.data()[i]=0.2f+0.03f*i;}
    std::vector<float> initial(state.data(),state.data()+2*D);
    std::vector<float> original(records.data(),records.data()+NREC*R);
    std::vector<float> expected_rec=original, expected_out(T*H*S), expected_state(D);
    ggml_tensor dst,ts,tr,ti,tq,tk,tv,tg,tb;
    shape(ts,state.data(),D,2,1,1); shape(tr,records.data(),R,NREC,1,1);
    int32_t info[5]={0,-1,2,2,5}; ti.data=info;
    shape(tq,q.data(),S,HK,T,1); shape(tk,k.data(),S,HK,T,1);
    shape(tv,v.data(),S,H,T,1); shape(tg,g.data(),1,H,T,1); shape(tb,beta.data(),1,H,T,1);
    dst.src[0]=&tq; dst.src[1]=&tk; dst.src[2]=&tv; dst.src[3]=&tg;
    dst.src[4]=&tb; dst.src[5]=&ts; dst.src[6]=&tr; dst.src[7]=&ti;
    dst.data=out.data(); dst.op[1]=1;
    ggml_compute_params params{work.data(),0};
    // Independently replay records 2 and 3, then compute the two append
    // records 5 and 6. The unused records are distinct to expose offsets.
    for(int h=0;h<H;h++) {
        float s[S*S]; std::copy_n(initial.data()+h*S*S,S*S,s);
        for(int j=2;j<4;j++) for(int c=0;c<S;c++) for(int i=0;i<S;i++)
            s[c*S+i]=std::fmaf(original[j*R+H*S+HK*S+h],s[c*S+i],original[j*R+H*S+i]*original[j*R+h*S+c]);
        for(int t=0;t<T;t++) {
            float delta[S]; const float gv=std::exp(g.data()[t*H+h]);
            for(int c=0;c<S;c++) {
                float kv=0; for(int i=0;i<S;i++) kv+=s[c*S+i]*k.data()[t*S+i];
                delta[c]=(v.data()[t*H*S+h*S+c]-gv*kv)*beta.data()[t*H+h];
            }
            for(int c=0;c<S;c++) {
                float o=0; for(int i=0;i<S;i++) {
                    s[c*S+i]=std::fmaf(gv,s[c*S+i],k.data()[t*S+i]*delta[c]);
                    o+=s[c*S+i]*q.data()[t*S+i];
                }
                expected_out[t*H*S+h*S+c]=o/std::sqrt(float(S));
                expected_rec[(5+t)*R+h*S+c]=delta[c];
            }
            if(h<HK) for(int i=0;i<S;i++) expected_rec[(5+t)*R+H*S+i]=k.data()[t*S+i];
            expected_rec[(5+t)*R+H*S+HK*S+h]=gv;
        }
        std::copy_n(s,S*S,expected_state.data()+h*S*S);
    }
    ggml_compute_forward_gated_delta_net_lazy_one_chunk(&params,&dst,0,H);
    for(int i=0;i<2*D;i++) eq(state.data()[i],initial[i]); // -1 never commits state
    for(int i=0;i<NREC*R;i++) eq(records.data()[i],expected_rec[i]);
    for(int i=0;i<T*H*S;i++) eq(out.data()[i],expected_out[i]);
    // Replay the original absolute set into a different row, then the newly
    // appended set in place. Both heads must reach the reference state.
    dst.op[1]=2; dst.op[2]=S; dst.op[3]=H; dst.op[4]=HK;
    info[1]=1; info[2]=2; info[3]=2;
    ggml_compute_forward_gated_delta_net_lazy_one_chunk(&params,&dst,0,H);
    info[0]=1; info[1]=1; info[2]=2; info[3]=5;
    ggml_compute_forward_gated_delta_net_lazy_one_chunk(&params,&dst,0,H);
    for(int i=0;i<D;i++) {eq(state.data()[i],initial[i]); eq(state.data()[D+i],expected_state[i]);}
    state.check(); records.check(); out.check(); work.check(); q.check(); k.check(); v.check(); g.check(); beta.check();
    std::puts("PASS lazy GDN: absolute record offsets, append sentinel, replay, two heads, canaries (UBSan)");
}
'''
with tempfile.TemporaryDirectory(prefix="gdn57-") as tmp:
    cpp = Path(tmp) / "test.cpp"
    exe = Path(tmp) / "test"
    cpp.write_text(preamble + kernel + test)
    subprocess.run([os.environ.get("CXX", "c++"), "-std=c++17", "-O1", "-Wall", "-Wextra", "-Werror", "-pedantic", "-fsanitize=undefined", "-fno-sanitize-recover=all", str(cpp), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
