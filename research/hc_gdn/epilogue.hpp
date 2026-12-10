#pragma once
#include <cmath>
#include <cstdint>
#if defined(__HIPCC__)
#define HD __host__ __device__
#else
#define HD
#endif
namespace q4r {
HD inline float sigmoid(float x){return 1.0f/(1.0f+expf(-x));}
HD inline float softplus(float x){return x>20.0f?x:logf(1.0f+expf(x));}
HD inline float inject_weight(float x){return 2.0f*sigmoid(0.25f*x+0.0f)+0.0f;}
HD inline float block_out(float moe,float shared,float gate){return moe+shared*sigmoid(gate);}
HD inline float combine(float residual,float block,float w){return residual+block*w;}
struct Gates {float beta,decay;};
HD inline Gates merged_gate(float beta,float alpha,float dt,float a){
    return {sigmoid(beta),softplus(alpha+dt)*a};
}
#undef HD
}
