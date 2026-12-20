// Host-only validation. The order and sentinel traversal mirror the pinned
// scalar descriptor builder and strided consumer. No device barrier simulation.
int main(int argc, char ** argv) {
    assert(argc==2);
    int expected=atoi(argv[1]), present=0;
    std::mt19937 rng(39);
    for (int n : {1,16,511,512,1024,2048,2049,4096}) for (int mode : {1,2}) {
        int k=mode==1?768:4096, m=mode==1?4096:768;
        const bool ok=mode==expected && (n==512 || n==1024 || n==2048);
        mmq_args a{GGML_TYPE_MXFP4,&present,&present,512,512,1,1,n,n*10,k,m};
        assert(fork_compact_shape(a.type_x,false,35,true,512,512,1,1,n,n*10,k,m)==ok);
        assert(fork_compact_supported(a,false,35)==ok);
        assert(!fork_compact_supported(a,true,35) && !fork_compact_supported(a,false,30));
        for(auto p : {&a.nchannels_x,&a.nchannels_y,&a.nsamples_x,&a.nsamples_y,
                      &a.ncols_max,&a.ncols_dst,&a.ncols_x,&a.nrows_x}) {
            ++*p; assert(!fork_compact_supported(a,false,35)); --*p;
        }
        a.ids_dst=nullptr; assert(!fork_compact_supported(a,false,35)); a.ids_dst=&present;
        a.expert_bounds=nullptr; assert(!fork_compact_supported(a,false,35)); a.expert_bounds=&present;
        a.type_x=GGML_TYPE_Q4_K; assert(!fork_compact_supported(a,false,35));
        if (!ok) continue;
        int j=fork_compact_j(n*10,512);
        assert(j==(n==512 ? 16 : n==1024 ? 48 : 64));
        for (int trial=0;trial<34;trial++) {
            int count[512]{};
            for (int row=0;row<n;row++) {
                int start=trial==0 ? 0 : trial==1 ? row*10%512 : rng()%512;
                int step=trial<2 ? 1 : 2*(rng()%256)+1;
                for(int l=0;l<10;l++) ++count[(start+l*step)%512];
            }
            int blocks=(n*10+j-1)/j, idx=0;
            std::vector<uint32_t> desc(blocks+512,UINT32_MAX);
            std::vector<std::vector<int>> seen(512);
            for (int e=0;e<512;e++) {
                seen[e].resize(count[e]);
                for (int t=0;t*j<count[e];t++) {
                    assert(t<65536 && idx<int(desc.size()));
                    desc[idx++]=uint32_t(e)|(uint32_t(t)<<16);
                }
            }
            for (int b=0;b<blocks;b++) for(int i=b;i<int(desc.size()) && desc[i]!=UINT32_MAX;i+=blocks) {
                int e=desc[i]&0xffff, t=desc[i]>>16;
                assert(e<512 && t*j<count[e]);
                for (int l=t*j;l<std::min((t+1)*j,count[e]);l++) ++seen[e][l];
            }
            for(auto & expert:seen) for (int copies:expert) assert(copies==1);
        }
    }
    assert(fork_compact_shape(GGML_TYPE_IQ4_NL,false,35,true,512,512,1,1,512,5120,2560,640));
}
