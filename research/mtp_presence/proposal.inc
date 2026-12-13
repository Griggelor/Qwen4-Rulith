                    // Keep the rejection verifier's recorded q coupled to the exact draw.
                    const llama_token_data_array * proposal = cur_p;
                    std::array<llama_token_data,10> storage;
                    llama_token_data_array adjusted{};
                    if (!sp.q4r_recent.empty() && n_seq==1 && n_embd==8192 && n_mtp_layers==1 &&
                        !is_mem_shared && !chain_heads && params.n_max==2 && !dp.result_q &&
                        dp.n_max==2 && sp.qscale==1.0f && result.size()==sp.q->size() &&
                        q4r_presence::adjust(cur_p->data,cur_p->size,sp.q4r_recent,result,storage)) {
                        adjusted={storage.data(),cur_p->size,-1,true};
                        proposal=&adjusted;
                        static std::atomic<bool> observed[2]{};
                        if (!observed[result.size()].exchange(true,std::memory_order_relaxed)) {
                            std::fprintf(stderr,"Q4R_MTP_PRESENCE schema=1 position=%d adjusted=1\n",int(result.size())+1);
                        }
                    }
                    id = common_sampler_spec_draw_q(proposal, sp.temp, sp.top_k, sp.top_p, sp.min_p, sp.qscale, *sp.rng,
                            sp.q->emplace_back());
