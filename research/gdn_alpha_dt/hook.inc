#if defined(GGML_USE_HIP)
    // Keep only the dt input through the physical MUL output. Separate
    // opt-in from the arithmetic experiment. No change to prior scheduler
    // ownership or original loop's skip decisions.
    static const bool q4r_alpha_on=q4r_gdn_alpha_flag("Q4R_EXPERIMENTAL_GDN_ALPHA");
    static const bool q4r_alpha_dt_on=q4r_gdn_alpha_flag("Q4R_EXPERIMENTAL_GDN_ALPHA_DT_DEP");
    if (q4r_alpha_on && q4r_alpha_dt_on && !disable_fusion && params && params->add_alloc_dep &&
        GGML_CUDA_CC_IS_RDNA3_5(ggml_cuda_info().devices[cuda_ctx->device].cc) &&
        ggml_cuda_info().devices[cuda_ctx->device].warp_size==32 &&
        !getenv("STRIX_SKIP_NODES") && !getenv("STRIX_REPEAT")) {
        for(int i=0;i<cgraph->n_nodes;++i){
            if(cgraph->nodes[i]->op!=GGML_OP_ADD)continue;
            q4r_gdn_alpha::DtDependency dep;
            if(!q4r_gdn_alpha::dt_dependency(cgraph,i,true,true,true,true,true,dep))continue;
            params->add_alloc_dep(params->user_data,dep.dt,dep.dst);
            static std::atomic<bool> observed[3]{};
            const int hi=dep.h==32?0:dep.h==48?1:2;
            if(!observed[hi].exchange(true,std::memory_order_relaxed))
                fprintf(stderr,"Q4R_GDN_ALPHA_DT_DEP schema=1 registered=1 H=%d T=1 N=1\n",dep.h);
        }
    }
#endif
