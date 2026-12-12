#if defined(GGML_USE_HIP)
    // Keep only the measured minimal two F32 roots through the physical ADD.
    // Preserve all original HC/MoE lifetime decisions and skip order.
    static const bool q4r_tail_on=q4r_hc_tail_flag("Q4R_EXPERIMENTAL_HC_LATE_TAIL");
    static const bool q4r_tail_deps_on=q4r_hc_tail_flag("Q4R_EXPERIMENTAL_HC_LATE_TAIL_DEPS");
    if(q4r_tail_on&&q4r_tail_deps_on&&!disable_fusion&&params&&params->add_alloc_dep&&
       GGML_CUDA_CC_IS_RDNA3_5(ggml_cuda_info().devices[cuda_ctx->device].cc)&&
       ggml_cuda_info().devices[cuda_ctx->device].warp_size==32&&
       !getenv("STRIX_SKIP_NODES")&&!getenv("STRIX_REPEAT")){
        for(int i=0;i<cgraph->n_nodes;++i){
            if(cgraph->nodes[i]->op!=GGML_OP_MUL)continue;
            q4r_hc_tail::Dependencies dep;
            if(!q4r_hc_tail::dependencies(cgraph,i,true,true,true,true,true,dep))continue;
            params->add_alloc_dep(params->user_data,dep.routed,dep.dst);
            params->add_alloc_dep(params->user_data,dep.shared,dep.dst);
            static std::atomic<bool> observed[2][8][2]{};
            const int ei=dep.e==2048?0:1,ki=dep.k==2?0:1;
            if(!observed[ei][dep.t-1][ki].exchange(true,std::memory_order_relaxed))
                fprintf(stderr,"Q4R_HC_LATE_TAIL_DEP schema=1 registered=2 E=%d T=%d K=%d\n",dep.e,dep.t,dep.k);
        }
    }
#endif
