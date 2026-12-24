"""Install after Test67. Retain all original shape, checkpoint and media vetoes."""
from pathlib import Path
import hashlib, runpy
here=Path(__file__).resolve().parent
prior=runpy.run_path(str(here.parent/'test67/pp67.py'))

selection=r'''
                            if (q4r_pp68::mode()) {
                                const int mode68=q4r_pp68::mode();
                                // Retain the initial near-end checkpoint. When spaced checkpoints
                                // are enabled, reject any split that changes their spacing decision,
                                // whether this batch itself obtains a checkpoint or not.
                                bool safe68=safe67;
                                if(do_checkpoint && safe68 && ckpt_anchors() && batch_start>0 &&
                                    rest67>=3072 && slot.prompt.checkpoints.empty()) safe68=false;
                                if(do_checkpoint && safe68 && !ckpt_anchors()) {
                                    const int64_t end68=batch_start+q4r_pp68::alternative(int(rest67));
                                    const auto same68=[&](int64_t ref) {
                                        return (end68>=ref+anchor_spacing(end68,n_prompt_all))==
                                            (batch_start+2048>=ref+anchor_spacing(batch_start+2048,n_prompt_all));
                                    };
                                    if ((batch_start>0 && !same68(batch_start)) ||
                                        (!slot.prompt.checkpoints.empty() && !same68(slot.prompt.checkpoints.back().n_tokens))) safe68=false;
                                }
                                const int reason68=!safe68 ? 1 : q4r_pp68::manual() ? 2 : mode68==2 ? 3 : 0;
                                const auto plan68=tail68.choose(int(slot.task->id),int(batch_start),int(rest67),
                                    safe68,reason68==0);
                                if(!reason68) n_batch_slot=plan68.limit;
                                std::fprintf(stderr,"Q4R_PP68 req=%d start=%lld remain=%lld safe=%d mode=%d phase=%d base_n=%d trial_n=%d base_us=%d trial_us=%d plan=%d actual_limit=%d reason=%d\n",
                                    int(slot.task->id),(long long)batch_start,(long long)rest67,int(safe68),mode68,
                                    plan68.phase,plan68.base_n,plan68.trial_n,plan68.base_us,plan68.trial_us,
                                    plan68.limit,n_batch_slot,reason68);
                            }
'''

start=r'''
        const bool time68=split_dict66 && slots.size()==1 && ctx_dft &&
            q4r63::flag("Q4R_TEST67",true) && q4r_pp68::mode() && batch.view.size()>0 &&
            slots.front().task && !slots.front().truncated && !slots.front().task->tokens.has_mtmd &&
            !slots.front().prompt.tokens.has_mtmd && !slots.front().audio_stream &&
            (slots.front().state==SLOT_STATE_PROCESSING_PROMPT || slots.front().state==SLOT_STATE_DONE_PROMPT);
        int64_t start68=0;
        int pair68=0,req68=-1;
        const bool final68=time68 && slots.front().state==SLOT_STATE_DONE_PROMPT;
        if(time68) {
            req68=int(slots.front().task->id);
            pair68=tail68.probe(req68,int(batch.view.tokens.front().pos[0]),int(batch.view.size()),final68);
            if(pair68) { llama_synchronize(ctx_tgt); llama_synchronize(ctx_dft); }
            start68=ggml_time_us();
        }
'''
end=r'''
        if(time68 && batch.view.size()>0) {
            if(pair68) { llama_synchronize(ctx_tgt); llama_synchronize(ctx_dft); }
            const auto dt68=ggml_time_us()-start68;
            const auto &v68=batch.view.tokens;
            const int a68=int(v68.front().pos[0]),b68=int(v68.back().pos[0]),n68=int(batch.view.size());
            if(pair68) tail68.finish(req68,a68,b68,n68,final68,dt68);
            std::fprintf(stderr,"Q4R_BLOCK68 req=%d first=%d last=%d rows=%d final=%d us=%lld sync=%d pair=%d\n",
                req68,a68,b68,n68,int(final68),(long long)dt68,int(pair68!=0 || time67),pair68);
        }
'''

def install(src):
    key='tools/server/server-context.cpp'
    path=src/key
    data=path.read_bytes()
    s=data.decode().replace('\r\n','\n')
    def edit(old,new):
        nonlocal s
        if s.count(old)!=1: raise ValueError('pp68 anchor '+old[:90])
        s=s.replace(old,new)
    edit('    bool split_dict66=false;', '    q4r_pp68::planner tail68;\n    bool split_dict66=false;')
    edit('    bool load_model(common_params & params) {','    bool load_model(common_params & params) {\n        tail68=q4r_pp68::planner{};')
    old=prior['planner']
    guard='if (apply67 || (mode67 && std::strcmp(mode67,"shadow")==0)) {'
    new=old.replace(guard,'const bool old67=apply67 || (mode67 && std::strcmp(mode67,"shadow")==0);\n                        if (old67 || q4r_pp68::mode()) {')
    new=new.replace('const int plan67=','if (old67) {\n                            const int plan67=')
    new=new.replace('plan67,n_batch_slot);','plan67,n_batch_slot);\n                            }'+selection)
    assert new.count('Q4R_PP68 ')==1
    edit(old,new)
    edit(prior['timing_start'],prior['timing_start']+start)
    edit(prior['timing_end'],prior['timing_end']+end)
    fault='        if (ret != 0) {\n            if (q4r_dual) {\n                // No retry on a possibly mutated partial target/draft prefix.'
    edit(fault,fault.replace('            if (q4r_dual)','            if (pair68) tail68.cancel();\n            if (q4r_dual)'))
    s=(here/'pp68.h').read_text(encoding='utf-8').replace('#pragma once','')+'\n'+s
    b=(s.replace('\n','\r\n') if b'\r\n' in data else s).encode()
    path.write_bytes(b)
    return {key:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())}
