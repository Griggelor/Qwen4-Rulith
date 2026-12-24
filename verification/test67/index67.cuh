// Each block produces IDs in original column order. Thus a merge with
// first-column tie breaking is also stable across two differently sized halves.
template<int ITEMS,bool MERGE>
static __global__ void __launch_bounds__(1024) q4r_partition67(
        const float * src,int * dst,const int * partial,int cols,int parts,bool prune) {
    constexpr int BLOCK=1024, NWAVES=32, k=2048;
    const int row=blockIdx.x/parts, part=blockIdx.x%parts;
    const int left=MERGE ? 0 : (cols*part)/parts;
    const int n=MERGE ? 4096 : (cols*(part+1))/parts-left;
    const int tid=threadIdx.x, lane=tid%32, wave=tid/32;
    const uint64_t lanes_below=(1ull<<lane)-1;
    const float * base=src+size_t(row)*cols;
    int * out=dst+size_t(blockIdx.x)*k;
    __shared__ uint32_t whist[32][128],hist[256],sel_bucket,sel_above,wave_eq[32];
    uint32_t key[ITEMS];
    uint32_t hi=0,lo=0;
#pragma unroll
    for(int j=0;j<ITEMS;++j){
        const int c=j*BLOCK+tid;
        uint32_t x=0;
        if(c<n){
            const int id=MERGE ? partial[size_t(row)*4096+c] : left+c;
            x=top_k_float_to_ordered(base[id]);
            // Same order as the reference used at this length. Preserve
            // key zero for parallel radix. Padding has its own validity bit.
            if(cols<=131072 && !x) x=1;
        }
        key[j]=x;
        if(prune && j%4==0) q4r_bound62::pair(x,hi,lo);
    }
    // Two distinct sampled cells per lane certify a lower bound for k=2048.
    // If even one lane lacks a second sample, lo becomes zero. Never prune ties.
    if(prune) {
        for(int d=16;d;d>>=1) lo=min(lo,__shfl_xor(lo,d,32));
        if(!lane) wave_eq[wave]=lo;
        __syncthreads();
        lo=wave_eq[lane];
        for(int d=16;d;d>>=1) lo=min(lo,__shfl_xor(lo,d,32));
    }
    // @RADIX67@
    // Reuse dead histogram LDS. Low and high halves count strictly better
    // and equal entries, always within 1024 per tile, never across tiles.
#pragma unroll 1
    for(int j=0;j<ITEMS;++j){
        const bool valid=j*BLOCK+tid<n;
        const auto g=__ballot(valid && key[j]>prefix);
        const auto e=__ballot(valid && key[j]==prefix);
        if(!lane) whist[wave][j]=uint32_t(__popcll(g))+(uint32_t(__popcll(e))<<16);
    }
    __syncthreads();
    if(tid<ITEMS){
        uint32_t tally=0;
        for(int w=0;w<32;++w){
            const uint32_t old=whist[w][tid];
            whist[w][tid]=tally;
            tally+=old;
        }
        hist[tid]=tally;
    }
    __syncthreads();
    if(!tid){
        uint32_t pos=0,eq=0;
        for(int j=0;j<ITEMS;++j){
            const uint32_t tile=hist[j];
            hist[j]=pos+min(eq,desired);
            hist[128+j]=desired-min(eq,desired);
            pos+=tile&65535u;
            eq+=tile>>16;
        }
    }
    __syncthreads();
#pragma unroll 1
    for(int j=0;j<ITEMS;++j){
        const int c=j*BLOCK+tid;
        const uint64_t g=__ballot(c<n && key[j]>prefix);
        const uint64_t e=__ballot(c<n && key[j]==prefix);
        const uint32_t rank=whist[wave][j];
        const uint32_t ge=(rank&65535u)+__popcll(g&lanes_below);
        const uint32_t eq=(rank>>16)+__popcll(e&lanes_below);
        const uint32_t limit=hist[128+j];
        if(c<n && (key[j]>prefix || (key[j]==prefix && eq<limit))){
            out[hist[j]+ge+min(eq,limit)]=MERGE ? partial[size_t(row)*4096+c] : left+c;
        }
    }
    GGML_UNUSED(eq_total);
}

static bool q4r_index67(ggml_cuda_pool & pool,const float * src,int * dst,
        int64_t cols,int64_t rows,int64_t k,cudaStream_t stream) {
    const auto & dev=ggml_cuda_info().devices[ggml_cuda_get_device()];
    if(k!=2048 || cols<65536 || cols>262144 || rows<1 || rows>2048 ||
            dev.cc!=GGML_CUDA_CC_OFFSET_AMD+0x1151 || dev.warp_size!=32) return false;
    const auto opt=[](const char * name,int fallback=0) {
        const char * p=getenv(name);
        return !p ? fallback : !strcmp(p,"1") ? 1 : !strcmp(p,"2") ? 2 : 0;
    };
    static const int split=opt("Q4R_I2_67"), filter=opt("Q4R_I3_67");
    static std::atomic<bool> bad{false};
    const int parts=cols>131072 ? 2 : 1;
    if(!(parts==2 ? split : filter) || bad.load() ||
            opt("Q4R_TEST67",1)!=1 || opt("Q4R_TEST63",1)!=1 || opt("Q4R_PROFILE",1)!=1 ||
            opt("STRIX_TOP_K_ROWS",1)!=1 || getenv("STRIX_TOP_K_ROWS_BLOCK") ||
            getenv("STRIX_TOP_K_ROWS_MIN") || !opt("Q4R_NANO_TOPK62")) return false;
    const bool check=opt("Q4R_NANO_TOPK62")==2 || (parts==2 && split==2) || filter==2 || opt("Q4R_NANO_CHECK67")==1;
    if(check) {
        hipStreamCaptureStatus capture=hipStreamCaptureStatusNone;
        CUDA_CHECK(hipStreamIsCapturing(stream,&capture));
        if(opt("GGML_CUDA_DISABLE_GRAPHS")!=1 || capture!=hipStreamCaptureStatusNone) return false;
    }
    const size_t count=size_t(rows)*2048;
    ggml_cuda_pool_alloc<int> tmp(pool,parts==2 ? 2*count : 1);
    ggml_cuda_pool_alloc<int> test(pool,check ? count : 1);
    int * target=check ? test.get() : dst;
    q4r_partition67<128,false><<<rows*parts,1024,0,stream>>>(
        src,parts==2 ? tmp.get() : target,nullptr,int(cols),parts,filter!=0);
    CUDA_CHECK(cudaGetLastError());
    if(parts==2){
        q4r_partition67<4,true><<<rows,1024,0,stream>>>(src,target,tmp.get(),int(cols),1,false);
        CUDA_CHECK(cudaGetLastError());
    }
    if(check){
        // Keep the original result, including its unspecified internal order.
        if(parts==2) top_k_parallel_radix_cuda(pool,src,dst,int(cols),int(rows),2048,stream);
        else top_k_rows_launch<1024>(src,dst,int(cols),int(rows),2048,stream);
        CUDA_CHECK(cudaGetLastError());
        std::vector<int> a(count),b(count);
        CUDA_CHECK(cudaMemcpyAsync(a.data(),target,count*sizeof(int),cudaMemcpyDeviceToHost,stream));
        CUDA_CHECK(cudaMemcpyAsync(b.data(),dst,count*sizeof(int),cudaMemcpyDeviceToHost,stream));
        CUDA_CHECK(cudaStreamSynchronize(stream));
        for(size_t i=0;i<count;i+=2048) std::sort(b.begin()+i,b.begin()+i+2048);
        if(a!=b){
            bad.store(true);
            fprintf(stderr,"Q4R_INDEX67 mismatch=1 disabled=1 reference=1\n");
            return true;
        }
    }
    static std::atomic<unsigned> seen{0};
    unsigned bit=1u<<((parts-1)*3+(rows>4?2:rows>1?1:0));
    if(!(seen.fetch_or(bit)&bit))
        fprintf(stderr,"Q4R_INDEX67 parts=%d filter=%d rows=%d cols=%d checked=%d candidate_bytes=%llu\n",
            parts,int(filter!=0),int(rows),int(cols),int(check),(unsigned long long)(parts==2 ? 2*count*sizeof(int):0));
    return true;
}
