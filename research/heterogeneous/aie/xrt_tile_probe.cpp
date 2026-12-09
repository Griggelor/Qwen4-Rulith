// Separate Windows developer proof. Never links into or loads from llama-server.
// Only run a locally built, trusted xclbin and its matching instruction stream.
#include "array_fixture.hpp"
#include <boost/version.hpp>
static_assert(BOOST_VERSION == 108700, "Pinned Boost 1.87.0 required");
#include <xrt/xrt_device.h>
#include <xrt/xrt_hw_context.h>
#include <xrt/xrt_kernel.h>
#include <xrt/xrt_bo.h>
#include <chrono>
#include <cstring>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
static std::vector<uint32_t> instructions(const char * path){
    std::ifstream f(path,std::ios::binary|std::ios::ate);
    auto n=f.tellg();
    if(n<=0||n>16*1024*1024||n%4)throw std::runtime_error("instruction size");
    std::vector<uint32_t> words(size_t(n)/4);
    f.seekg(0);
    if(!f.read(reinterpret_cast<char*>(words.data()),n))throw std::runtime_error("instruction read");
    return words;
}
int main(int argc,char ** argv){
    try{
        if(argc!=4)throw std::runtime_error("usage: q4r-npu-proof --synthetic-npu-proof|--synthetic-npu-array-proof DESIGN.xclbin INSTRUCTIONS.bin");
        const std::string mode=argv[1];
        const bool array=mode=="--synthetic-npu-array-proof";
        if(!array&&mode!="--synthetic-npu-proof")throw std::runtime_error("explicit research mode required");
        const size_t input_bytes=array?q4r_array::input_bytes:q4r_dma::input_bytes;
        const size_t output_words=array?q4r_array::output_words:q4r_dma::output_words;
        auto words=instructions(argv[3]);
        xrt::device device(0);
        xrt::xclbin design{std::string(argv[2])};
        std::string name;
        for(const auto& k:design.get_kernels())if(k.get_name().rfind("MLIR_AIE",0)==0){
            if(!name.empty())throw std::runtime_error("ambiguous MLIR_AIE kernel");name=k.get_name();
        }
        if(name.empty())throw std::runtime_error("MLIR_AIE kernel absent");
        device.register_xclbin(design);
        xrt::hw_context context(device,design.get_uuid());
        xrt::kernel kernel(context,name);
        xrt::bo inst(device,words.size()*4,xrt::bo::flags::cacheable,kernel.group_id(1));
        xrt::bo input(device,input_bytes,xrt::bo::flags::host_only,kernel.group_id(3));
        xrt::bo output(device,output_words*4,xrt::bo::flags::host_only,kernel.group_id(4));
        std::memcpy(inst.map<void*>(),words.data(),words.size()*4);
        inst.sync(XCL_BO_SYNC_BO_TO_DEVICE);
        auto * in=input.map<uint8_t*>();
        auto * out=output.map<uint32_t*>();
        for(int profile=0;profile<3;++profile){
            for(uint32_t trial=1;trial<=3;++trial){
                std::vector<uint8_t> data;
                std::vector<uint32_t> expected;
                if(array){
                    auto f=q4r_array::make(profile,trial*719u+13u);
                    data=std::move(f.input);expected=std::move(f.expected);
                }else{
                    auto f=q4r_dma::make(profile,trial*719u+13u);
                    data.assign(f.input.begin(),f.input.end());expected.assign(f.expected.begin(),f.expected.end());
                }
                if(data.size()!=input_bytes||expected.size()!=output_words)throw std::runtime_error("fixture ABI size");
                auto start=std::chrono::steady_clock::now();
                std::memcpy(in,data.data(),data.size());
                std::memset(out,0xa5,output_words*4);
                input.sync(XCL_BO_SYNC_BO_TO_DEVICE);
                output.sync(XCL_BO_SYNC_BO_TO_DEVICE);
                xrt::run run(kernel);
                run.set_arg(0,3u);
                run.set_arg(1,inst);
                run.set_arg(2,uint32_t(words.size()));
                run.set_arg(3,input);
                run.set_arg(4,output);
                run.start();
                auto status=run.wait(10000u);
                if(status!=ERT_CMD_STATE_COMPLETED){
                    // Do not retry or publish output. A driver hang can still
                    // prevent abort from returning; use an isolated machine.
                    run.abort();
                    throw std::runtime_error("NPU run not completed");
                }
                output.sync(XCL_BO_SYNC_BO_FROM_DEVICE);
                auto stop=std::chrono::steady_clock::now();
                if(std::memcmp(out,expected.data(),output_words*4))throw std::runtime_error("synthetic tile parity/status/padding failed");
                std::cout<<"Q4R_NPU_TILE PASS cores="<<(array?32:1)<<" profile="<<profile<<" trial="<<trial
                    <<" wall_us="<<std::chrono::duration<double,std::micro>(stop-start).count()<<"\n";
            }
        }
        std::cout<<"SYNTHETIC_NPU_PROOF PASS; not production MMQ parity or throughput\n";
        return 0;
    }catch(const std::exception& e){std::cerr<<"Q4R_NPU_PROOF FAIL: "<<e.what()<<"\n";return 1;}
}
