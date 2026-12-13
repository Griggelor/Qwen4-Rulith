                            static const bool q4r_presence_on=[]{
                                const char * s=std::getenv("Q4R_EXPERIMENTAL_MTP_PRESENCE");
                                return s && std::strcmp(s,"1")==0;
                            }();
                            if (q4r_presence_on) {
                                slot.spec_sample.q4r_recent.clear();
                                if (params_base.speculative.types.size()==1 &&
                                    params_base.speculative.types.front()==COMMON_SPECULATIVE_TYPE_DRAFT_MTP &&
                                    n_draft_max==2) {
                                    q4r_presence_snapshot(slot.smpl.get(),model_tgt,slot.spec_sample.q4r_recent);
                                }
                            }
