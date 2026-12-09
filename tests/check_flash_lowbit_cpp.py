"""Exact source helpers and host fragment extraction, not physical GPU."""
import json,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=json.loads((root/"instrumentation/flash_lowbit_reuse.json").read_bytes())["edits"][0]["after"]
fragments=src[src.index("template<ggml_type type> struct q4r_lowbit_fragment;"):src.index("static bool q4r_flash_lowbit_enabled()")]
code=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <random>
#define __device__
#define __forceinline__ inline
#define GGML_CUDA_CC_IS_RDNA3_5(cc) ((cc)==1151)
enum ggml_type { GGML_TYPE_Q4_0,GGML_TYPE_IQ4_NL,GGML_TYPE_Q5_1,GGML_TYPE_Q4_K,GGML_TYPE_Q8_0,GGML_TYPE_Q6_K };
struct half2{float x,y;};
struct int2{int x,y;};
struct block_q4_0{float d;uint8_t qs[16];};
using block_iq4_nl=block_q4_0;
struct block_q5_1{half2 dm;uint8_t qh[4],qs[16];};
struct block_q4_K{half2 dm;uint8_t scales[12],qs[128];};
struct block_q8_1{half2 ds;int8_t qs[32];};
constexpr int QI4_0=4,QI5_1=4,QR4_K=2,QI8_1=8;
int get_int_b4(const void * p,int i){int v;std::memcpy(&v,(const uint8_t *)p+4*i,4);return v;}
int get_int_b2(const void * p,int i){return get_int_b4(p,i);}
float __half2float(float x){return x;}
float __low2float(half2 x){return x.x;}
const int8_t kvalues_iq4nl[16]={-127,-104,-83,-65,-49,-35,-22,-10,1,13,25,38,53,69,89,113};
int2 get_int_from_table_16(int v,const int8_t * table){
    uint32_t a=0,b=0;
    for(int i=0;i<4;++i){
        a|=uint32_t(uint8_t(table[(uint32_t(v)>>(8*i))&15]))<<(8*i);
        b|=uint32_t(uint8_t(table[(uint32_t(v)>>(8*i+4))&15]))<<(8*i);
    }
    return {int(a),int(b)};
}
int ggml_cuda_dp4a(int a,int b,int c){
    for(int i=0;i<4;++i)c+=int(int8_t(uint32_t(a)>>(8*i)))*int(int8_t(uint32_t(b)>>(8*i)));
    return c;
}
// Host-only scalar surrogate epilogues; native float parity remains a
// device reference comparison. No claim about HIP instruction rounding.
template<int vdr> float vec_dot_q4_0_q8_1_impl(const int * v,const int * u,float d,half2 ds){
    int sum=0;
    for(int i=0;i<vdr;++i)for(int j=0;j<4;++j){
        sum+=int((uint32_t(v[i])>>(8*j))&15)*int(int8_t(uint32_t(u[2*i])>>(8*j)));
        sum+=int((uint32_t(v[i])>>(8*j+4))&15)*int(int8_t(uint32_t(u[2*i+1])>>(8*j)));
    }
    return d*(sum*ds.x-(8*vdr/QI4_0)*ds.y);
}
template<int vdr> float vec_dot_q5_1_q8_1_impl(const int * vl,const int * vh,const int * u,half2 dm,half2 ds){
    int sum=0;
    for(int i=0;i<vdr;++i)for(int j=0;j<4;++j){
        int l=((uint32_t(vl[i])>>(8*j))&15)|(((uint32_t(vh[i])>>j)&1)<<4);
        int h=((uint32_t(vl[i])>>(8*j+4))&15)|(((uint32_t(vh[i])>>(16+j))&1)<<4);
        sum+=l*int(int8_t(uint32_t(u[2*i])>>(8*j)));
        sum+=h*int(int8_t(uint32_t(u[2*i+1])>>(8*j)));
    }
    return sum*(dm.x*ds.x)+(dm.y*ds.y)/(QI5_1/vdr);
}
float vec_dot_q4_K_q8_1_impl_vmmq(const int * v,const int * u,const uint8_t * sc,const uint8_t * m,half2 dm,const float * d8){
    float ds=0,ms=0;
    for(int i=0;i<2;++i){
        int a=0,b=0;
        for(int k=0;k<2;++k)for(int j=0;j<4;++j){
            int x=int((uint32_t(v[k])>>(8*j+4*i))&15),y=int(int8_t(uint32_t(u[2*i+k])>>(8*j)));
            a+=x*y;b+=y;
        }
        ds+=d8[i]*(a*sc[i]);ms+=d8[i]*(b*m[i]);
    }
    return dm.x*ds-dm.y*ms;
}
'''+fragments+r'''
int main(){
    std::mt19937 rng(1501);
    int shapes=0;
    for(auto type:{GGML_TYPE_Q4_0,GGML_TYPE_IQ4_NL,GGML_TYPE_Q5_1,GGML_TYPE_Q4_K,GGML_TYPE_Q8_0,GGML_TYPE_Q6_K})
    for(int cc:{1151,1100})for(int wave:{32,64})for(bool routed:{false,true})for(bool fused:{false,true})
    for(bool contiguous:{false,true})for(int k:{640,2048,2560})for(int m:{640,2048,2560})for(int e:{256,512})
    for(int t=1;t<=9;++t)for(int picks:{8,10})for(int y:{1,8,10})for(int samples:{1,2})for(bool enabled:{false,true}){
        bool expected=enabled&&type<=GGML_TYPE_Q4_K&&cc==1151&&wave==32&&routed&&!fused&&contiguous&&e==512&&t>=2&&t<=8&&picks==10&&(y==1||y==10)&&samples==1&&((k==2560&&m==640)||(k==640&&m==2560&&type!=GGML_TYPE_Q4_K));
        assert(q4r_flash_lowbit_shape(type,cc,wave,routed,fused,contiguous,k,m,e,t,picks,y,samples,1,1,enabled)==expected);++shapes;
    }
    for(int kind=1;kind<=4;++kind)for(int t=2;t<=8;++t)for(int r4:{0,1,2,3})
        assert(q4r_lowbit_reference_rows(kind,t,r4)==((kind==2&&t<=4)||(kind==3&&(r4&1))?4:2));
    int fragments=0;
    for(int trial=0;trial<1024;++trial){
        block_q4_0 q4[2]{};block_iq4_nl iq[2]{};block_q5_1 q5[2]{};block_q4_K qk[2]{};
        int idx=trial%2;
        q4[idx].d=iq[idx].d=0.25f;q5[idx].dm={0.125f,-0.5f};qk[idx].dm={0.03125f,0.0625f};
        for(auto &x:q4[idx].qs)x=rng();
        for(auto &x:iq[idx].qs)x=rng();
        for(auto &x:q5[idx].qs)x=rng();
        for(auto &x:q5[idx].qh)x=rng();
        for(auto &x:qk[idx].qs)x=rng();
        for(auto &x:qk[idx].scales)x=rng();
        block_q8_1 y[8]{};
        for(int reuse=0;reuse<4;++reuse){
            for(auto &b:y){b.ds={0.125f,0.25f};for(auto &x:b.qs)x=int(rng()%256)-128;}
            for(int iqs:{0,2}){
                const auto a=q4r_lowbit_fragment<GGML_TYPE_Q4_0>::load(q4,idx,iqs);
                const auto b=q4r_lowbit_fragment<GGML_TYPE_IQ4_NL>::load(iq,idx,iqs);
                const auto c=q4r_lowbit_fragment<GGML_TYPE_Q5_1>::load(q5,idx,iqs);
                int s4=0,si=0,s5=0;
                uint32_t hi=uint32_t(get_int_b4(q5[idx].qh,0));
                for(int j=4*iqs;j<4*iqs+8;++j){
                    s4+=(q4[idx].qs[j]&15)*y[0].qs[j]+(q4[idx].qs[j]>>4)*y[0].qs[j+16];
                    si+=kvalues_iq4nl[iq[idx].qs[j]&15]*y[0].qs[j]+kvalues_iq4nl[iq[idx].qs[j]>>4]*y[0].qs[j+16];
                    s5+=((q5[idx].qs[j]&15)|(((hi>>j)&1)<<4))*y[0].qs[j]+((q5[idx].qs[j]>>4)|(((hi>>(j+16))&1)<<4))*y[0].qs[j+16];
                }
                assert(a.dot(y,iqs)==q4[idx].d*(s4*y[0].ds.x-4*y[0].ds.y));
                assert(b.dot(y,iqs)==(iq[idx].d*y[0].ds.x)*si);
                assert(c.dot(y,iqs)==s5*(q5[idx].dm.x*y[0].ds.x)+(q5[idx].dm.y*y[0].ds.y)/2);
                fragments+=3;
            }
            for(int iqs=0;iqs<32;iqs+=2){
                auto f=q4r_lowbit_fragment<GGML_TYPE_Q4_K>::load(qk,idx,iqs);
                int grp=2*(iqs/8),start=4*((iqs/2)%4);
                float ds=0,ms=0;
                for(int i=0;i<2;++i){
                    int g=grp+i;
                    int sc=g<4?qk[idx].scales[g]&63:(qk[idx].scales[g+4]&15)|((qk[idx].scales[g-4]>>6)<<4);
                    int mn=g<4?qk[idx].scales[g+4]&63:(qk[idx].scales[g+4]>>4)|((qk[idx].scales[g]>>6)<<4);
                    int dot=0,sum=0;
                    for(int j:{start,start+1,start+2,start+3,start+16,start+17,start+18,start+19}){
                        int w=(qk[idx].qs[16*grp+j]>>(4*i))&15;
                        dot+=w*y[g].qs[j];sum+=y[g].qs[j];
                    }
                    ds+=y[g].ds.x*(dot*sc);ms+=y[g].ds.x*(sum*mn);
                }
                assert(f.dot(y,iqs)==qk[idx].dm.x*ds-qk[idx].dm.y*ms);
                ++fragments;
            }
        }
    }
    printf("Flash lowbit reuse: %d admission cases, %d fragment/dot host cases PASS\n",shapes,fragments);
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(code,encoding="utf-8")
    subprocess.run(["g++","-std=c++17","-O2","-ffp-contract=off","-Wall","-Wextra","-Werror","-Wno-unknown-pragmas","-fno-strict-aliasing",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
