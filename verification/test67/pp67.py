"""Install the measured last-two-block planner and an opt-in check profile."""
from pathlib import Path
import hashlib
here=Path(__file__).resolve().parent
planner=r'''
                    const int64_t rest67=n_prompt_all-batch_start;
                    if (split_dict66 && rest67>2048 && rest67<4096 && n_batch_slot==2048 &&
                            n_batch_prompt==2048 && n_ubatch==2048 && n_batch>=2048 && slots.size()==1 &&
                            batch.size()==0 && slot.can_split() && !has_mtmd && !input_tokens.has_mtmd &&
                            !slot.prompt.tokens.has_mtmd && !slot.truncated && !slot.audio_stream && !wait_shared &&
                            !slot.spec_is_replay && !q4r_dual && alora_scale<=0 && slot.task->decision.order.empty() &&
                            slot.task->type==SERVER_TASK_TYPE_COMPLETION && q4r63::flag("Q4R_TEST67",true)) {
                        static const q4r_pp67::profile costs67(std::getenv("Q4R_PP_COST67"));
                        const char * mode67=std::getenv("Q4R_PP67");
                        const bool apply67=mode67 && std::strcmp(mode67,"1")==0;
                        if (apply67 || (mode67 && std::strcmp(mode67,"shadow")==0)) {
                            bool safe67=!do_checkpoint || (ckpt_edges() && !think_end);
                            const bool periodic67=(do_checkpoint && prefix48_safe(slot)) || disk52_safe(slot);
                            for(int64_t p=batch_start+1;safe67 && p<n_prompt_all;++p) {
                                if ((do_checkpoint && spans.is_turn_start(p)) ||
                                    (periodic67 && p%q4r48::PrefixIndex::step()==0)) safe67=false;
                            }
                            const int plan67=costs67.choose((int)rest67,safe67);
                            if (apply67) n_batch_slot=plan67;
                            std::fprintf(stderr,"Q4R_PP67 start=%lld remain=%lld safe=%d profile=%d plan=%d actual_limit=%d\n",
                                (long long)batch_start,(long long)rest67,int(safe67),int(costs67.valid),plan67,n_batch_slot);
                        }
                    }
'''
control=r'''
    if (split63r3 && read("Q4R_TRIAL67","check")==1 && read("Q4R_TEST67","1")!=0) {
        const char * const flags[][2]={
            {"GGML_CUDA_DISABLE_GRAPHS","1"},{"Q4R_NANO_CHECK67","1"},{"Q4R_HEAD67","check"},
            {"Q4R_NANO_E1_67","1"},{"Q4R_NANO_E2_67","1"},{"Q4R_NANO_P1_67","1"},{"Q4R_NANO_P2_67","1"},
            {"Q4R_NANO_PAIR54","1"},{"Q4R_NANO_W1_60","1"},{"Q4R_GDP67","1"},{"Q4R_NANO_TOPK62","2"},
            {"Q4R_I2_67","2"},{"Q4R_I3_67","2"},{"Q4R_PP67","shadow"}};
        for (auto & flag:flags) {
            const int state=read(flag[0],flag[1]);
            if (state==0 || (state<0 && !set(flag[0],flag[1]))) {
                SRV_ERR("Q4R_TRIAL67 check configuration conflict at %s\n",flag[0]);
                return false;
            }
        }
        SRV_INF("%s","Q4R_TRIAL67 requested=check graphs=off require_per_kernel_evidence=1\n");
    }
'''
timing_start=r'''
        const bool time67=split_dict66 && slots.size()==1 && ctx_dft &&
            q4r63::flag("Q4R_TEST67",true) && q4r63::flag("Q4R_PP_TIME67") &&
            slots.front().task && !slots.front().truncated && !slots.front().task->tokens.has_mtmd &&
            !slots.front().prompt.tokens.has_mtmd && !slots.front().audio_stream &&
            (slots.front().state==SLOT_STATE_PROCESSING_PROMPT || slots.front().state==SLOT_STATE_DONE_PROMPT);
        int64_t start67=0;
        if (time67) {
            llama_synchronize(ctx_tgt);
            llama_synchronize(ctx_dft);
            start67=ggml_time_us();
        }
'''
timing_end=r'''
        if (time67 && batch.view.size()>0) {
            llama_synchronize(ctx_tgt);
            llama_synchronize(ctx_dft);
            const auto dt67=ggml_time_us()-start67;
            const auto & v67=batch.view.tokens;
            std::fprintf(stderr,"Q4R_PP_TIME67 first=%d last=%d rows=%zu final=%d us=%lld\n",
                    int(v67.front().pos[0]),int(v67.back().pos[0]),size_t(batch.view.size()),
                    int(slots.front().state==SLOT_STATE_DONE_PROMPT), (long long)dt67);
        }
'''

def install(src):
    result={}
    for name,anchor,ins in [('server-context.cpp','                    // add prompt tokens for processing in the current batch',planner),
                            ('server.cpp','    // Unknown models, disabled master and explicit feature values untouched.',control)]:
        key='tools/server/'+name
        p=src/key
        data=p.read_bytes()
        s=data.decode().replace('\r\n','\n')
        if s.count(anchor)!=1: raise ValueError(name)
        s=s.replace(anchor,ins+anchor)
        if name=='server-context.cpp':
            for marker,body in [('        const int64_t t_dec0 = st ? ggml_time_us() : 0;',timing_start),
                                ('        if (guard64>=0 && slots.front().task',timing_end)]:
                if s.count(marker)!=1: raise ValueError(marker)
                s=s.replace(marker,body+marker)
            s=(here/'pp67.h').read_text().replace('#pragma once','')+'\n'+s
        b=(s.replace('\n','\r\n') if b'\r\n' in data else s).encode()
        p.write_bytes(b)
        result[key]=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    return result
