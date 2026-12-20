// CI control only. Production must reject this CPU-only runtime as an NPU.
#include "ort52.h"
#include <iostream>
#include <stdexcept>
using namespace q4r52;
void require(bool ok) { if (!ok) throw std::runtime_error("ORT CPU control failed"); }
int main() {
    float x[]={1,0,-1,2,1,0}, w[]={1,2,3,4,5,6}, out[]={7,8,9,10};
    require(!ort_ready() && !ort_mm(x,w,out,3,2,2) && out[0]==7 && out[3]==10);
    auto graph=ort52_detail::model(w,3,2,2);
    ort52_detail::runtime r;
    require(!r.init() && r.api && r.env && r.options);
    // New, separate options without provider/fallback restrictions exclusively
    // for the CPU oracle. No modified header or control is packaged.
    r.api->ReleaseSessionOptions(r.options);
    r.options=nullptr;
    auto check=[&](OrtStatus *s) {
        if (!s) return;
        std::cerr<<r.api->GetErrorMessage(s)<<std::endl;
        r.api->ReleaseStatus(s);
        throw std::runtime_error("ORT control failure");
    };
    check(r.api->CreateSessionOptions(&r.options));
    check(r.api->CreateSessionFromArray(r.env,graph.data(),graph.size(),r.options,&r.session));
    check(r.api->CreateCpuMemoryInfo(OrtArenaAllocator,OrtMemTypeDefault,&r.memory));
    int64_t in_shape[]={2,3}, out_shape[]={2,2};
    check(r.api->CreateTensorWithDataAsOrtValue(r.memory,x,sizeof(x),in_shape,2,ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT,&r.input));
    check(r.api->CreateTensorWithDataAsOrtValue(r.memory,out,sizeof(out),out_shape,2,ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT,&r.output));
    const char* names[]={"X","Y"};
    const OrtValue* inputs[]={r.input};
    check(r.api->Run(r.session,nullptr,names,inputs,1,names+1,1,&r.output));
    require(out[0]==-2 && out[1]==-2 && out[2]==4 && out[3]==13);
    std::cout<<"PASS ORT 1.21 CPU oracle, transposed weights, production refused CPU-only DLL"<<std::endl;
}
