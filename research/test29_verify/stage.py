"""Apply a bounded common + server delta after replaying Test28."""
import hashlib,sys
from pathlib import Path
src=Path(sys.argv[1])
here=Path(__file__).resolve().parent
def read(name,sha):
    global path,s
    path=src/name
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError("unexpected source "+name)
    s=raw.decode()
def change(a,b):
    global s
    if s.count(a)!=1: raise ValueError("anchor "+repr(a[:90]))
    s=s.replace(a,b)
def save():
    path.write_bytes(s.encode())
    print(path,hashlib.sha256(path.read_bytes()).hexdigest())

read("common/q4r_presence.hpp","ea97d942a186b0a1f661876d50ef7ac4ad747051d75b16eccd3053a6f7ee71cf")
change("prefix.size()>1","prefix.size()>2")
change("(!prefix.empty() && prefix.front()==c.id)","std::find(prefix.begin(),prefix.end(),c.id)!=prefix.end()")
change("// Stable order","// Position three evicts the two oldest tokens and includes both draft tokens.\n// Stable order")
save()

read("common/speculative.cpp","063e4251f6866cd8e770f6f36f832f5936a04befde1d2c0006aac4bd63e1954d")
change("!sp.q4r_recent.empty() && n_seq==1 && n_embd==8192 && n_mtp_layers==1 &&",
       "!sp.q4r_recent.empty() && n_seq==1 && (n_embd==8192 || n_embd==10240) && n_mtp_layers==1 &&")
change("!is_mem_shared && !chain_heads && q4r_presence::depth_two(params.n_max,dp.n_max) &&",
       "!is_mem_shared && !chain_heads && params.n_max>=1 && params.n_max<=3 && dp.n_max>0 && result.size()<3 &&")
change("                const float * h_row = q4r_defer_hrow ? nullptr :", """                // Native sampled MTP only. A finished draft has no consumer for
                // its last nextn row. Fetch continuing rows at the original lazy site.
                static const bool allow_defer29=[]{
                    auto on=[](const char * name,bool absent){
                        const char * v=std::getenv(name);
                        return v ? !std::strcmp(v,"1") : absent;
                    };
                    return on("Q4R_EXPERIMENTAL_AUTO26",false) && on("Q4R_PROFILE",true) &&
                           on("Q4R_MTP29",true) && !std::getenv("Q4R_EXPERIMENTAL_MTP2_DEFER_HROW");
                }();
                const bool defer29=q4r_defer_hrow || (allow_defer29 && n_seq==1 && n_mtp_layers==1 &&
                        !is_mem_shared && !chain_heads && dparams.at(seq_id).sample &&
                        dparams.at(seq_id).sample->q4r_recent.size()==64 &&
                        dparams.at(seq_id).seed==LLAMA_DEFAULT_SEED &&
                        (n_embd==8192 || n_embd==10240));
                const float * h_row = defer29 ? nullptr :""")
change("                if (q4r_defer_hrow) {","                if (defer29) {")
change("static std::atomic<bool> observed[2]{};","static std::atomic<bool> observed[3]{};")
change('std::fprintf(stderr,"Q4R_MTP_PRESENCE schema=1 position=%d adjusted=1\\n",int(result.size())+1);',
       'std::fprintf(stderr,"Q4R_MTP_PRESENCE schema=1 position=%d adjusted=1\\n",int(result.size())+1);\n'
       '                            std::fprintf(stderr,"Q4R_DRAFT29 width=%d position=%d adjusted=1\\n",int(n_embd),int(result.size())+1);')
save()

read("common/sampling.cpp","4d76dfdca1a7232cc4efde1d20d9d8b418669ac916c880574c165a8557a954db")
change('''    if (!eq("general.architecture","qwen4exp") || !eq("general.file_type","7") ||
        !eq("qwen4exp.block_count","41") || !eq("qwen4exp.expert_count","256") ||
        !eq("qwen4exp.nextn_predict_layers","1")) return;''','''    const bool qwen=eq("general.file_type","7") && eq("qwen4exp.block_count","41") &&
        eq("qwen4exp.expert_count","256") && eq("qwen4exp.nextn_predict_layers","1");
    const bool flash=llama_model_n_embd(model)==2560 && llama_model_n_head(model)==24 &&
        llama_model_n_head_kv(model)==2 && llama_model_n_layer(model)==48 &&
        eq("qwen4exp.expert_count","512");
    if (!eq("general.architecture","qwen4exp") || !(qwen || flash)) return;''')
anchor="// the distribution common_sampler_sample draws from at idx:"
change(anchor,(here/"shortlist.inc").read_text()+"\n"+(here/"target.inc").read_text()+"\n"+anchor)
change('''    gsmpl->set_logits(ctx, idx);

    auto & cur_p = gsmpl->cur_p;

    llama_sampler_apply(gsmpl->rbudget, &cur_p);

    const int n = llama_sampler_chain_n(gsmpl->chain);
    for (int i = 0; i + 1 < n; ++i) {''','''    const int first=q4r_target29(gsmpl,ctx,idx);
    auto & cur_p = gsmpl->cur_p;
    if (!first) {
        gsmpl->set_logits(ctx, idx);
        llama_sampler_apply(gsmpl->rbudget, &cur_p);
    }
    const int n = llama_sampler_chain_n(gsmpl->chain);
    for (int i = first; i + 1 < n; ++i) {''')
save()

read("tools/server/server-context.cpp","e70316d28b0e41cf12c6e47ba553e487ec9a9476d39611a593c85a5ba6785260")
change("    bool q4r_vision_history = false;","    bool q4r_history29=false, q4r_proposal29=false;\n    bool q4r_vision_history = false;")
change('        q4r_clone26=safe26 && flash26 && q4r_env_state("Q4R_SKIP_SAMPLER_CLONE")==-1;',r'''        const bool eligible29=requested26 && pure28 && (target_ok || flash26) && !q4r_dual &&
                !params_base.speculative.has_synth() && ctx_dft && params_base.n_parallel==1 &&
                params_base.n_gpu_layers!=0 && max26>=1 && max26<=3 &&
                q4r_feature_on(true,master,q4r_env_state("Q4R_MTP29"));
        q4r_clone26=(safe26 || eligible29) && flash26 && q4r_env_state("Q4R_SKIP_SAMPLER_CLONE")==-1;
        q4r_history29=q4r_feature_on(eligible29,master,q4r_env_state("Q4R_MTP_NO_HISTORY_COPY")) &&
                (!has_mmproj || q4r_env_state("Q4R_EXPERIMENTAL_MTP_VISION_HISTORY")==-1 ||
                                q4r_env_state("Q4R_EXPERIMENTAL_MTP_VISION_HISTORY")==1);
        q4r_proposal29=eligible29 && head && llama_model_n_layer_nextn(head)==1 &&
                llama_model_n_embd_out(head)==llama_model_n_embd_out(model_tgt) &&
                q4r_env_state("Q4R_EXPERIMENTAL_MTP_PRESENCE")==1;
        if(requested26) SRV_INF("Q4R_MTP29 family=%s history=%d proposal=%d flash_clone_guard=%d\n",
                flash26?"flash":target_ok?"qwen":"other",int(q4r_history29),int(q4r_proposal29),int(q4r_clone26));''')
change("const bool q4r_no_history_copy = ((q4r_profile_history",
       "const bool q4r_no_history_copy = (q4r_history29 && common_speculative_q4r_pure_mtp(spec.get())) ||\n                            (((q4r_profile_history")
change("                            params_base.speculative.types.front() == COMMON_SPECULATIVE_TYPE_DRAFT_MTP;",
       "                            params_base.speculative.types.front() == COMMON_SPECULATIVE_TYPE_DRAFT_MTP);")
change("                                if (pure && depth2 && params_base.n_parallel==1) {",
       """                                // Preserve Test28's seeded proposal, even on a Flash sidecar.
                                const bool extend=q4r_proposal29 && slot.task->params.sampling.seed==LLAMA_DEFAULT_SEED;
                                if (pure && ((depth2 && q4r_q8_family(model_tgt)) || extend) && params_base.n_parallel==1) {""")
save()
