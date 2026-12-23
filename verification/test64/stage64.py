"""Install Test64 on the exact R6 server. No GGUF, sampler or HIP ABI edits."""
from pathlib import Path
import hashlib

here=Path(__file__).resolve().parent
def install(src):
    folder=src/'tools/server'
    ctx=folder/'server-context.cpp'
    common=folder/'server-common.cpp'
    def read(path,expected):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError('input drift '+path.name)
        return path.read_text(encoding='utf-8')
    c=read(common,'9107aa381c508820fda9c6ccf974c9f3c2521bc905b4d97cf5b828de9282760e')
    s=read(ctx,'f5cebf4e57c4ba18a9e5add4ec931d34c6a9f2002a403fc857d4763573cf7fc7')
    def edit(a,b):
        nonlocal s
        if s.count(a)!=1: raise ValueError('anchor '+a[:70])
        s=s.replace(a,b)
    # Embed the header so the pinned file inventory remains closed.
    a='struct server_slot {'
    edit(a,(here/'nano64.h').read_text(encoding='utf-8').replace('#pragma once','')+'\n'+a)
    a='    int peak_rows63=0;'
    edit(a,a+'''
    mutable q4r64::recovery retry64;
    q4r64::bank bank64;
    long long guard_us64=0,clone_us64=0,bank_us64=0;
    unsigned long long avoided64=0,clones64=0;''')
    a='        q4r_segment63.clear(); round63=0; peak_rows63=0;'
    edit(a,a+'''
        retry64={}; bank64={};
        guard_us64=clone_us64=bank_us64=0;
        avoided64=clones64=0;''')
    a='    auto * encoder=guard && slot.vision63.sticky ? slot.vision63.cpu.get() : mctx;'
    edit(a,r'''    // encode_mtmd_chunk is reached on a batch miss. Keep the CPU context
    // alive while its batch is referenced and available for a second rescue.
    if (slot.retry64.take(guard,slot.vision63.sticky)) {
        slot.vision63.sticky=false;
        SLT_INF(slot,"Q4R_IMAGE64 req=%d event=reenter idx=%zu\n",int(slot.task->id),idx);
    }
'''+a)
    a='        if (q4r_vision63r4::resolve(slot.vision63,llama_get_model(slot.ctx_tgt),mbatch,items,res)) return 0;'
    edit(a,r'''        const bool gpu64=slot.vision63.params.use_gpu && !slot.vision63.sticky;
        const bool numeric64=gpu64 && res==0 && mbatch && !items.empty() &&
            std::all_of(items.begin(),items.end(),[&](const q4r_vision63r4::input & item){
                return mtmd_input_chunk_get_n_tokens(item.chunk)>0 && mtmd_batch_get_output_embd(mbatch.get(),item.chunk)!=nullptr;
            });
        const bool ok64=q4r_vision63r4::resolve(slot.vision63,llama_get_model(slot.ctx_tgt),mbatch,items,res);
        if (q4r64::enabled()) {
            const bool rescued64=ok64 && gpu64 && slot.vision63.sticky;
            if (rescued64) slot.retry64.rescued(numeric64,
                q4r63::flag("Q4R_REENTER64",true) && !q4r63::flag("Q4R_VISION_AB63R4"));
            if (q4r63::trace()) SLT_INF(slot,"Q4R_IMAGE64 req=%d event=batch idx=%zu chunks=%zu gpu=%d rescued=%d pending=%d ok=%d total_us=%lld\n",
                int(slot.task->id),idx,items.size(),int(gpu64),int(rescued64),int(slot.retry64.pending),int(ok64),(long long)(ggml_time_us()-encode57));
        }
        if (ok64) return 0;''')
    # The independent split-head fast path changes only redundant host copies.
    a='split_width63r6=false;'
    edit(a,a+'\n    bool split_fast64=false;')
    a='        const bool ask6=q4r63::flag("Q4R_SPLIT_WIDTH63R6");'
    edit(a,r'''        split_fast64=q4r64::enabled() && q4r63::flag("Q4R_SPLIT_FAST64",true) &&
                pair6 && pure28 && mtp_only && owner35 && !q4r_dual && ctx_dft &&
                !params_base.speculative.has_synth() && params_base.n_parallel==1 &&
                params_base.n_gpu_layers!=0 && nano61_bounds && max26<=3 && draft28.n_max<=3 &&
                nano61_on && q4r_nano60::enabled() && nano61_profile && nano61_controls && nano61_overrides &&
                q4r_env_state("Q4R_MTP29")!=0 && q4r_nano62::table_opt_in();
        if (nano33 && q4r63::trace()) SRV_INF("Q4R_TEST64 active=%d split_fast=%d rollback=%u\n",
            int(q4r64::enabled()),int(split_fast64),llama_n_rs_seq(ctx_tgt));
'''+a)
    a='                        const bool q4r_no_history_copy = (q4r_vision_skip && slot.image_skip57) ||'
    edit(a,'''                        const bool fast64=split_fast64 && !slot.spec_is_replay && !slot.audio_stream &&
                                !slot.prompt.tokens.has_mtmd && !slot.task->tokens.has_mtmd &&
                                !std::getenv("Q4R_MTP_NO_HISTORY_COPY") && !std::getenv("Q4R_EXPERIMENTAL_MTP_VISION_HISTORY") &&
                                !changed39 && n_draft_max>=1 && n_draft_max<=3 &&
                                common_speculative_q4r_pure_mtp(spec.get());
                        if (fast64 && !q4r_history29 && !q4r_profile_history) slot.avoided64+=slot.prompt.tokens.size();
                        const bool q4r_no_history_copy = fast64 || (q4r_vision_skip && slot.image_skip57) ||''')
    edit('q4r_nano62::clone_opt_in(q4r_nano60_active,','''q4r_nano62::clone_opt_in(q4r_nano60_active ||
                        (split_fast64 && !slot.audio_stream && n_draft>=1 && n_draft<=3 &&
                         !slot.rt45.copy() && !slot.spec_sample.width32 && !branch53.pending &&
                         !g_muse39_runtime_updated.load(std::memory_order_acquire) &&
                         common_speculative_q4r_pure_mtp(spec.get())),''')
    a='                if (need_clone) ++slot.q4r_clone_kept;'
    edit(a,'''                if (verify6>=0 && q4r64::enabled()) {
                    slot.clone_us64+=ggml_time_us()-verify6;
                    slot.clones64+=!need_clone;
                }
'''+a)
    a='            if (slot.stats.n_gen==1) segment.clear();'
    edit(a,a+'''
            const bool bank64=q4r64::enabled() && q4r63::trace() && q4r63::flag("Q4R_BANK64",true);
            const auto time64=bank64 ? ggml_time_us() : 0;''')
    a='                segment.push_back(t);\n            }'
    edit(a,a+'''
            if (bank64) {
                if (segment.empty() || shadow_origin40==3) slot.bank64.cut();
                else slot.bank64.push(t);
                slot.bank_us64+=ggml_time_us()-time64;
            }''')
    edit('                        slot.q4r_segment63.clear();','                        slot.q4r_segment63.clear(); slot.bank64.cut();')
    a='            SLT_INF(*this,"Q4R_END55 gen='
    edit(a,r'''            if (q4r64::enabled() && q4r63::trace() && (bank64.probes || guard_us64 || clone_us64 || avoided64)) {
                SLT_INF(*this,"Q4R_END64 req=%d rounds=%llu guard_us=%lld clone_path_us=%lld skipped=%llu history_saved=%llu cancelled=%d truncated=%d\n",
                    int(task->id),round63,guard_us64,clone_us64,clones64,avoided64,int(cancelled55),int(truncated));
                SLT_INF(*this,"Q4R_BANK64 req=%d probes=%llu matches=%llu top1=%llu top4=%llu evicted=%llu repeat=%llu cycle=%llu us=%lld\n",
                    int(task->id),bank64.probes,bank64.matches,bank64.top1,bank64.top4,bank64.evictions,bank64.repeats,bank64.cycles,bank_us64);
            }
'''+a)
    a='        // Validate every target output before any speculative verifier or sampler'
    edit(a,'''        const auto guard64=q4r64::enabled() ? tick63r6() : -1;
        const bool nano64=q4r_guard63_nano(model_tgt);
'''+a)
    edit('if (q4r_guard63_nano(model_tgt)) {\n            if (spec && common_speculative_q4r_pure_mtp','if (nano64) {\n            if (spec && common_speculative_q4r_pure_mtp')
    a='\n        // TODO: avoid restoring the draft context and re-evaluating the drafted tokens when not needed'
    edit(a,'''        const auto checked64=guard64>=0 ? ggml_time_us() : -1;
        if (guard64>=0) slots.front().guard_us64+=checked64-guard64;

'''+a)
    edit('batch.view.size()>4 && slots.size()==1 && q4r_guard63_nano(model_tgt)','batch.view.size()>4 && slots.size()==1 && nano64')
    a='        // handle `n_cmpl > 1` tasks - when the main prompt is processed, activate all child tasks too'
    edit(a,r'''        if (guard64>=0 && slots.front().task && slots.front().state!=SLOT_STATE_GENERATING && batch.view.size()>0) {
            const auto & s64=slots.front();
            const auto & v64=batch.view.tokens;
            std::fprintf(stderr,"Q4R_BLOCK64 req=%d start=%d last=%d rows=%zu guard_begin=%lld guard_end=%lld end=%lld output=%d\n",
                int(s64.task->id),int(v64.front().pos[0]),int(v64.back().pos[0]),size_t(batch.view.size()),
                (long long)guard64,(long long)checked64,(long long)ggml_time_us(),int(has_output));
        }
'''+a)
    # Link the HTTP body to the rendered prompt and the post-splice task by ID.
    edit('        // process prompt\n        std::vector<server_tokens> inputs;', '''        const auto tokenize64=q4r64::enabled() && q4r63::trace() ? ggml_time_us() : -1;
        size_t rendered64=0;
        // process prompt
        std::vector<server_tokens> inputs;''')
    edit('inputs.push_back(process_mtmd_prompt(ctx_server.mctx, prompt.get<std::string>(), files, ctx_server.init_opt));',
         '''const auto rendered=prompt.get<std::string>();
            rendered64=rendered.size();
            inputs.push_back(process_mtmd_prompt(ctx_server.mctx, rendered, files, ctx_server.init_opt));''')
    a='            task.tokens = std::move(inputs[i]);\n            task.params = server_schema::eval_llama_cmpl_schema('
    edit(a,r'''            if (tokenize64>=0 && inputs.size()==1) {
                const auto tokenized64=ggml_time_us();
                size_t tool64=0, messages64=0, returns64=0, largest64=0;
                if (body60 && body60->contains("messages") && body60->at("messages").is_array()) {
                    for (const auto & msg:body60->at("messages")) {
                        ++messages64;
                        if (!msg.is_object() || !msg.contains("content") || !msg.at("content").is_string()) continue;
                        const size_t bytes=msg.at("content").get<std::string>().size();
                        largest64=std::max(largest64,bytes);
                        if (msg.contains("role") && msg.at("role")=="tool") { ++returns64; tool64+=bytes; }
                    }
                }
                SRV_INF("Q4R_INPUT64 req=%d body_bytes=%zu messages=%zu max_string=%zu tool_results=%zu tool_bytes=%zu rendered_bytes=%zu files=%zu entries=%zu tokenize_us=%lld\n",
                    int(task.id),req.body.size(),messages64,largest64,returns64,tool64,
                    rendered64 ? rendered64 : (prompt.is_string()?prompt.get<std::string>().size():size_t(0)),files.size(),inputs[i].size(),(long long)(tokenized64-tokenize64));
            }
'''+a)
    a='                            SRV_INF("Q4R_CTX63R3 prompt_entries='
    edit(a,r'''                            if (q4r64::enabled() && q4r63::trace())
                                SRV_INF("Q4R_LIMIT64 req=%d entries=%zu text=%zu media=%zu task_tokens=%d capacity=%d split=%d ubatch=%d\n",
                                    int(slot.task->id),input_tokens.size(),input_tokens.size()-q4r_ctx_media,q4r_ctx_media,
                                    int(slot.task->n_tokens()),int(slot.n_ctx),int(slot.can_split()),int(n_ubatch));
'''+a)
    a='        send_error(slot.task->id, error, type, slot.task->n_tokens(), slot.n_ctx);'
    edit(a,r'''        if (q4r64::enabled() && q4r63::trace())
            SRV_INF("Q4R_ERROR64 req=%d context=%d type=%d\n",int(slot.task->id),int(type==ERROR_TYPE_EXCEED_CONTEXT_SIZE),int(type));
'''+a)
    a='                            slot.cancelled55=true;'
    edit(a,a+r'''
                            if (q4r64::enabled() && q4r63::trace()) SRV_INF("Q4R_CANCEL64 req=%d active=1\n",int(task.id_target));''')
    for path,text in [(ctx,s),(common,c)]:
        path.write_bytes(text.replace('\n','\r\n').encode())
