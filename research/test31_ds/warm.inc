    q4r_seed31 seed31;
    bool enabled31=false;
    unsigned checked31=0;
    int64_t rows31=0, start31=0;
    size_t tail31=0, read31=0, copied31=0, seeded31=0, tensors31=0;

    void warm31(ggml_backend_t backend, const ggml_tensor * w, ggml_tensor * src,
                const ggml_tensor * idx, const std::vector<int32_t> & data) {
        if (!enabled31 || !reader || !reader->ok || !idx || idx->ne[1]<64) return;
        ++tensors31;
        rows31=std::max(rows31,idx->ne[1]);
        const auto it=bindings.find(w);
        if (it==bindings.end()) { seed31.clear(); return; }
        const int il=it->second.il, ip=it->second.ip, ig=layers[il].ig;
        auto & g=groups[ig];
        auto & l=g.lru;
        if (!g.host || is_borrowed(ig) || backend!=devices[g.id].backend ||
            g.dev.dev_newer || !g.n_slots || g.banks.size()!=3 || g.layers.empty() ||
            ip<0 || ip>=3 || layers[il].experts[ip]!=w || n_zero || trace ||
            std::any_of(g.scale_rows.begin(),g.scale_rows.end(),[](const auto & a){
                return std::any_of(a.begin(),a.end(),[](auto n){return n!=0;});
            }) || idx->type!=GGML_TYPE_I32 || idx->nb[0]!=sizeof(int32_t) ||
            idx->nb[1]%sizeof(int32_t) || idx->ne[0]<1 || idx->ne[0]>64 ||
            idx->ne[1]>65536 || idx->ne[2]!=1 || idx->ne[3]!=1) {
            seed31.clear(); return;
        }
        auto * bank=g.banks[ip];
        if (!bank || !bank->buffer || !src->buffer || src->type!=bank->type ||
            src->ne[0]!=bank->ne[0] || src->ne[1]!=bank->ne[1] ||
            src->ne[2]!=l.n_expert || bank->ne[2]<l.n_slots ||
            src->ne[3]!=1 || bank->ne[3]!=1 || src->nb[2]!=bank->nb[2] ||
            !ggml_is_contiguous(src) || !ggml_is_contiguous(bank)) {
            seed31.clear(); return;
        }
        std::vector<int> hits(l.n_expert,0);
        const size_t stride=idx->nb[1]/sizeof(int32_t);
        for (int64_t t=0;t<idx->ne[1];++t) for (int64_t j=0;j<idx->ne[0];++j) {
            const size_t k=t*stride+j;
            if (k>=data.size() || data[k]<0 || data[k]>=l.n_expert) { seed31.clear(); return; }
            ++hits[data[k]];
        }
        if (!seed31.prepare(l,il,int(g.layers.size()),ip,hits)) return;
        const size_t count=seed31.chosen.size();
        const bool published=seed31.stage(l,il,ip,[&](int e,int slot,int n){
            ggml_reset(ctx_views.get());
            auto view=[&](ggml_tensor * t,int offset) {
                auto * v=ggml_view_3d(ctx_views.get(),t,t->ne[0],t->ne[1],n,t->nb[1],t->nb[2],size_t(offset)*t->nb[2]);
                ggml_backend_view_init(v);
                return v;
            };
            auto * from=view(src,e);
            auto * to=view(bank,slot);
            ggml_backend_tensor_copy_async(backend,backend,from,to);
            // Once per projection check up to 4 MiB from a device copy. Stop
            // seeding on a mismatch, before the group can publish any keys.
            if (!(checked31 & (1u<<ip))) {
                ggml_backend_synchronize(backend);
                const size_t bytes=std::min(ggml_nbytes(from),size_t(4)*1024*1024);
                std::vector<uint8_t> a(bytes),b(bytes);
                ggml_backend_tensor_get(from,a.data(),0,bytes);
                ggml_backend_tensor_get(to,b.data(),0,bytes);
                LLAMA_LOG_INFO("Q4R_DS31_CHECK projection=%d bytes=%zu equal=%d\n",ip,bytes,int(a==b));
                if (a!=b) { enabled31=false; return false; }
                checked31|=1u<<ip;
            }
            return true;
        });
        if (published) {
            g.dev.host_newer=true;
            seeded31+=count;
            if (idx->ne[1]<256) tail31+=count;
        }
    }
