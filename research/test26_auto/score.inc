#ifdef GGML_USE_HIP
            if (!m.direct_prefill && !strcmp(m.a.kb->name,"q4r_flash_f16")) {
                const auto * tag=node->name;
                const int width=int(m.a.q->ne[1]/4);
                if (cuda_ctx->curr_stream_no || width<1 || width>4 || m.a.n_slots ||
                    strncmp(tag,"q4r_fx26_",9) || strlen(tag)!=13 || tag[9]<'2' || tag[9]>'3' ||
                    tag[10]!='_' || tag[11]<'0' || tag[11]>'4' || tag[12]<'0' || tag[12]>'9') return 0;
                const int family=tag[9]-'0', layer=10*(tag[11]-'0')+tag[12]-'0';
                if (layer>47) return 0;
                int & state=cuda_ctx->q4r_score26[family-2][layer][width-1];
                if (state<0) return 0;
                m.fx26=family;
                m.layer26=layer;
                if (!state) {
                    if (q4r_capturing26(*cuda_ctx)) return 0;
                    m.check=true;
                    m.mm=-1;
                    g_idx_dec_pending=m;
                    return 0;
                }
            }
#endif
