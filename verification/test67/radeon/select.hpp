// The Test26 and Complete launchers are included before this unit.
// Inspect only bounded GGUF metadata. Never open shards or read tensors.
namespace radeon67 {
class metadata {
    std::ifstream in;
    uint64_t remaining = 128ull << 20;
    void take(uint64_t bytes) {
        if (bytes > remaining) throw std::runtime_error("metadata bound");
        remaining -= bytes;
    }
    template<class T> T get() {
        T value{};
        take(sizeof(T));
        in.read(reinterpret_cast<char*>(&value),sizeof(T));
        return value;
    }
    std::string str() {
        const auto n=get<uint64_t>();
        if (n>4096) throw std::runtime_error("long key");
        take(n);
        std::string s(size_t(n),' ');
        in.read(s.data(),std::streamsize(n));
        return s;
    }
    void skip(uint64_t n) {
        take(n);
        in.ignore(std::streamsize(n));
    }
    void skip_value(uint32_t type) {
        const bool array=type==9;
        if (array) type=get<uint32_t>();
        const uint64_t count=array ? get<uint64_t>() : 1;
        constexpr unsigned widths[]={1,1,2,2,4,4,4,1,0,0,8,8,8};
        if (count>(1u<<24) || type>12 || type==9) throw std::runtime_error("array");
        if (type==8) {
            for(uint64_t i=0;i<count;++i) skip(get<uint64_t>());
        } else skip(count*widths[type]);
    }
public:
    explicit metadata(const fs::path& path) : in(path,std::ios::binary) {
        in.exceptions(std::ios::failbit|std::ios::badbit|std::ios::eofbit);
    }
    bool nano() {
        if (get<uint32_t>()!=0x46554747u) return false;
        const auto version=get<uint32_t>();
        if (version!=2 && version!=3) return false;
        (void)get<uint64_t>();
        const auto n=get<uint64_t>();
        if (n>65536) return false;
        bool arch=false;
        std::optional<uint32_t> blocks,dim,head,experts,used;
        for(uint64_t i=0;i<n;++i) {
            const auto key=str();
            const auto type=get<uint32_t>();
            if (key=="general.architecture") {
                if (arch || type!=8 || str()!="nemochonk") return false;
                arch=true;
                continue;
            }
            auto* field=key=="nemochonk.block_count" ? &blocks :
                key=="nemochonk.embedding_length" ? &dim :
                key=="nemochonk.nextn_predict_layers" ? &head :
                key=="nemochonk.expert_count" ? &experts :
                key=="nemochonk.expert_used_count" ? &used : nullptr;
            if (!field) { skip_value(type); continue; }
            if (type!=4 || field->has_value()) return false;
            *field=get<uint32_t>();
        }
        return arch && dim==3072u && ((blocks==40u && head.value_or(0)==0) ||
             (blocks==41u && head==1u && experts==512u && used==10u));
    }
};
static bool nano(int argc,wchar_t** argv) {
    std::wstring path=env(L"LLAMA_ARG_MODEL").value_or(L"");
    for(int i=1;i<argc;++i) {
        const std::wstring a=argv[i];
        if ((a==L"-m" || a==L"--model") && i+1<argc) path=argv[++i];
        else if(a.rfind(L"--model=",0)==0) path=a.substr(8);
    }
    try {
        return !path.empty() && fs::is_regular_file(fs::path(path)) && metadata(path).nano();
    } catch(...) {return false;}
}
static void select(int argc,wchar_t** argv) {
    const auto name=env(L"Q4R_RADEON67").value_or(DEFAULT67);
    const bool check=name==L"Check", control=name==L"Control";
    const bool parallel=name==L"Parallel", shadow=name==L"Shadow", shortlist=name==L"Shortlist";
    if (name==L"0" || !permitted63(L"Q4R_TEST67") || !permitted63(L"Q4R_TEST63") ||
        !permitted63(L"Q4R_TEST62") || !permitted63(L"Q4R_PROFILE") || !permitted63(L"Q4R_PERF_AUTO") ||
        env(L"Q4R_TRIAL67") || !nano(argc,argv)) {
        std::fprintf(stderr,"Q4R_RADEON67_SKIP original_controls=1\n");
        return;
    }
    if (!check && !control && !parallel && !shadow && !shortlist &&
        name!=L"Fast" && name!=L"Prefill") fail("unknown_radeon67");
    int set=0, matched=0, total=0;
    const auto option=[&](const wchar_t* key,const wchar_t* value) {
        ++total;
        if(!env(key)) {
            if(!SetEnvironmentVariableW(key,value) || env(key).value_or(L"")!=value) fail("set_radeon67");
            ++set;
        }
        if (env(key).value_or(L"")==value) ++matched;
        else {
            std::fprintf(stderr,"Q4R_OVERRIDE67 key=%ls\n",key);
            if(check) fail("check_conflict67");
        }
    };
    option(L"Q4R_NANO_PAIR54",L"1");
    option(L"Q4R_NANO_W1_60",L"1");
    if (!control) {
        option(L"Q4R_NANO_P1_67",L"1");
        option(L"Q4R_NANO_P2_67",L"1");
    }
    if (!control && name!=L"Prefill") {
        option(L"Q4R_NANO_E1_67",L"1");
        option(L"Q4R_NANO_E2_67",L"1");
        option(L"Q4R_GDP67",L"1");
        option(L"Q4R_HEAD67",check?L"check":shadow?L"shadow":shortlist?L"shortlist":L"exact");
        option(L"Q4R_NANO_TOPK62",check?L"2":L"1");
        option(L"Q4R_I2_67",check?L"2":L"1");
        option(L"Q4R_I3_67",check?L"2":L"1");
        if (parallel) option(L"Q4R_GDP_PARALLEL67",L"1");
        if (check) {
            option(L"Q4R_NANO_CHECK67",L"1");
            option(L"Q4R_PP67",L"shadow");
        } else if (env(L"Q4R_PP_COST67")) option(L"Q4R_PP67",L"1");
    }
    const auto head=env(L"Q4R_HEAD67").value_or(L"");
    graphs67=check || parallel || shadow || shortlist || head==L"check" || head==L"shadow" ||
        head==L"shortlist" || env(L"Q4R_GDP_PARALLEL67")==L"1" || env(L"Q4R_NANO_CHECK67")==L"1";
    for(const auto key:{L"STRIX_MMVQ_I8",L"STRIX_MMVQ_I8_CHECK",L"FORK_COMPACT_J",
        L"Q4R_N5_MXFP4",L"Q4R_N5_LAYOUT",L"STRIX_TOP_K_ROWS_MIN",L"STRIX_TOP_K_ROWS_BLOCK",
        L"Q4R_NANO_SCREEN54_SHADOW",L"Q4R_N5_ROUTE_REUSE",L"LLAMA_MMB",L"Q4R_NANO_MMB39",
        L"GGML_CUDA_MMQ_PREC",L"GGML_CUDA_GRAPH_OPT",L"LLAMA_TRUNK_DECODE_Q6K",
        L"NEMO_QKV_PACK",L"NEMO_FFN_FUSE"}) {
        if(env(key)) std::fprintf(stderr,"Q4R_INHERITED67 key=%ls\n",key);
    }
    std::fprintf(stderr,"Q4R_RADEON67 profile=%ls requested=%d set=%d matched=%d total=%d graphs_off=%d costs_present=%d\n",
        name.c_str(),int(matched==total),set,matched,total,int(graphs67),int(bool(env(L"Q4R_PP_COST67"))));
}
}
