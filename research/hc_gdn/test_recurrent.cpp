#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <vector>

// Reconstructed scalar-GDN generic wave32 arithmetic, no device/codegen claim.
// State [column][row], original ascending lane-strided accumulation and explicit FMA.
struct Token {
    std::vector<float> q,k,v;
    float log_decay,beta;
};
using State=std::vector<float>;
static bool same(const State&a,const State&b){
    return a.size()==b.size()&&std::memcmp(a.data(),b.data(),a.size()*sizeof(float))==0;
}
static float reduce(std::array<float,32> a){
    for(int shift=16;shift;shift/=2){
        auto prior=a;for(int l=0;l<32;++l)a[l]=prior[l]+prior[l^shift];
    }
    return a[0];
}
static State ref_step(State&state,const Token&t,int n){
    State out(n);
    const float g=std::exp(t.log_decay);
    for(int c=0;c<n;++c){
        std::array<float,32> kv{},attn{};
        for(int l=0;l<32;++l)for(int r=l;r<n;r+=32)kv[l]+=state[c*n+r]*t.k[r];
        const float delta=(t.v[c]-g*reduce(kv))*t.beta;
        for(int l=0;l<32;++l)for(int r=l;r<n;r+=32){
            auto& x=state[c*n+r];x=std::fma(g,x,t.k[r]*delta);
            attn[l]+=x*t.q[r];
        }
        out[c]=reduce(attn)*(1.0f/std::sqrt(float(n)));
    }
    return out;
}
static State paired_step(State&state,const Token&t,int n){
    State out(n);
    const float g=std::exp(t.log_decay);
    for(int c=0;c<n;c+=2){
        std::array<std::array<float,32>,2> kv{},attn{};
        for(int r=0;r<n;++r){
            float k=t.k[r];int lane=r%32;
            kv[0][lane]+=state[c*n+r]*k;kv[1][lane]+=state[(c+1)*n+r]*k;
        }
        float d[2]={(t.v[c]-g*reduce(kv[0]))*t.beta,(t.v[c+1]-g*reduce(kv[1]))*t.beta};
        for(int r=0;r<n;++r)for(int i=0;i<2;++i){
            auto& x=state[(c+i)*n+r];x=std::fma(g,x,t.k[r]*d[i]);attn[i][r%32]+=x*t.q[r];
        }
        for(int i=0;i<2;++i)out[c+i]=reduce(attn[i])*(1.0f/std::sqrt(float(n)));
    }
    return out;
}
static uint32_t next(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
static float sample(uint32_t&s){return float(int(next(s)%129)-64)/128;}
static Token token(uint32_t&s,int n){
    Token t{State(n),State(n),State(n),-std::abs(sample(s)),std::abs(sample(s))};
    for(int i=0;i<n;++i){t.q[i]=sample(s);t.k[i]=sample(s)/std::sqrt(float(n));t.v[i]=sample(s);}
    return t;
}
int main(){
    uint32_t seed=0xbad318;size_t checks=0;
    for(int n:{32,64,128})for(int width=1;width<=8;++width)for(int capacity:{1,4,8}){
        State initial(n*n);for(auto& x:initial)x=sample(seed);
        std::vector<Token> tokens;for(int i=0;i<width+2;++i)tokens.push_back(token(seed,n));
        State a=initial,b=initial;
        // Slots newest first. Unwritten older slots are caller-owned, sentinel unchanged.
        State sentinel(n*n,-1234.5f);
        std::vector<State> slots(capacity,sentinel),reference_states{initial};
        for(int i=0;i<width;++i){
            auto x=ref_step(a,tokens[i],n),y=paired_step(b,tokens[i],n);
            if(!same(x,y)||!same(a,b))throw std::runtime_error("full state parity");
            reference_states.push_back(a);
            int slot=width-1-i;if(slot<capacity)slots[slot]=b;
        }
        for(int slot=width;slot<capacity;++slot)if(!same(slots[slot],sentinel))return 1;
        for(int accepted=0;accepted<=width;++accepted){
            State restored=initial;
            int slot=width-accepted;
            if(accepted>0&&slot<capacity)restored=slots[slot];
            else for(int i=0;i<accepted;++i)paired_step(restored,tokens[i],n);
            State expected=reference_states[accepted];
            if(!same(restored,expected))throw std::runtime_error("rollback parity");
            for(int i=width;i<width+2;++i){
                auto x=ref_step(expected,tokens[i],n),y=paired_step(restored,tokens[i],n);
                if(!same(x,y)||!same(expected,restored))throw std::runtime_error("post-rollback state");
            }
            ++checks;
        }
    }
    // Exceptional alpha: compare explicit staged gate behavior by classification,
    // not NaN payload; no full-state nonfinite promotion.
    for(float x:{-std::numeric_limits<float>::infinity(),-21.0f,-0.0f,0.0f,20.0f,21.0f,
                 std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()}){
        float soft=x>20?x:std::log(1.0f+std::exp(x));
        float a=soft*(-0.5f);
        if(std::isnan(x)&&!std::isnan(a))return 1;
        if(x==std::numeric_limits<float>::infinity()&&a!=-x)return 1;
        if(x==-std::numeric_limits<float>::infinity()&&(a!=0||!std::signbit(a)))return 1;
    }
    std::cout<<"Q4R_GDN_RECURRENT_HOST PASS rollback_cases="<<checks<<"\n";
}
