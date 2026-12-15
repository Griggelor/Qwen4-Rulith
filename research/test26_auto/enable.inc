        char arch26[32]={};
        const bool flash26=model_tgt && llama_model_meta_val_str(model_tgt,"general.architecture",arch26,sizeof(arch26))==8 &&
                q4r_auto26::flash(arch26,llama_model_n_layer(model_tgt),llama_model_n_embd(model_tgt),
                                  llama_model_n_head(model_tgt),llama_model_n_head_kv(model_tgt));
        const int max26=spec ? common_speculative_n_max(spec.get()) : 0;
        const bool requested26=q4r_env_state("Q4R_EXPERIMENTAL_AUTO26")==1;
        const bool safe26=requested26 && ctx_dft && params_base.n_gpu_layers!=0 &&
                q4r_feature_on(true,master,q4r_env_state("Q4R_SINGLE_ADAPT")) &&
                q4r_auto26::eligible(target_ok||flash26,common_speculative_q4r_pure_mtp(spec.get()),
                        params_base.n_parallel,params_base.speculative.draft.n_min,max26,
                        params_base.speculative.has_synth(),params_base.speculative.draft.probabilistic,bool(q4r_dual));
        q4r_auto_active26=safe26 && spec_adapt_on();
        // Keep the original replay, PART/RS and rollback guards at the point of use.
        q4r_clone26=safe26 && flash26 && q4r_env_state("Q4R_SKIP_SAMPLER_CLONE")==-1;
        if(requested26) {
            SRV_INF("Q4R_AUTO26 schema=1 eligible=%d flash=%d max=%d clone_guard=%d\n",
                    int(q4r_auto_active26),int(flash26),max26,int(q4r_clone26));
        }
