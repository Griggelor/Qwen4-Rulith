"""Instrument the pinned R4 server. Keep split width opt-in separate from all copy paths."""
from pathlib import Path
import hashlib

BASE='818673c1b57639da9f08117c785a01e7adaa0b422e70e01d3c3610eb417f8258'


def apply(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=BASE:
        raise ValueError('server source drift')
    s=path.read_text(encoding='utf-8')
    def edit(a,b):
        nonlocal s
        if s.count(a)!=1:
            raise ValueError('server anchor ' + a[:75])
        s=s.replace(a,b)

    anchor='    void q4r_single_reset(const server_slot & slot, int cap) {'
    edit(anchor,r'''    // Timestamps use ggml-base's shared monotonic clock, like the HIP timeline.
    // These are host windows, not a claim that asynchronous kernels completed here.
    int64_t tick63r6() const {
        return q4r_nano36_active && q4r63::trace() && slots.size()==1 && slots.front().task ?
                ggml_time_us() : -1;
    }
    void span63r6(const char * phase, int64_t start, size_t rows, int code=0) const {
        if (start<0 || slots.size()!=1 || !slots.front().task) return;
        const auto end=ggml_time_us();
        const auto & s=slots.front();
        const bool generating=s.state==SLOT_STATE_GENERATING;
        std::fprintf(stderr,"Q4R_SPAN63R6 phase=%s req=%d round=%llu rows=%zu begin_us=%lld end_us=%lld status=%d\n",
            phase,int(s.task->id),generating ? s.round63+1 : 0ULL,rows,(long long)start,(long long)end,code);
    }

''' + anchor)
    def wrap(before,after,start,end,ident):
        edit(before,'const int64_t '+ident+'=tick63r6();\n'+start+before)
        edit(after,after+'\n'+end)
    wrap('common_speculative_draft(spec.get());','common_speculative_draft(spec.get());',
         '                ','                span63r6("draft",draft6,drafting.front()->spec_draft.size());','draft6')
    wrap('ret = llama_process(ctx_tgt, LLAMA_PROCESS_TYPE_DECODE, batch.view.get());',
         'if (ret == 0 && has_output) {\n                llama_synchronize(ctx_tgt);\n            }',
         '            ','            span63r6("target",target6,batch.view.size(),ret);','target6')
    wrap('ok = common_speculative_process(spec.get(), batch.view);',
         'ok = q4r_carry63r3(ctx_tgt,spec.get(),batch.view,"text");\n                }',
         '                ','                span63r6("carry",carry6,batch.view.size(),int(!ok));','carry6')
    wrap('const bool need_clone=q4r_need_sampler_clone(q4r_skip_clone || q4r_clone26 || nano_clone62,',
         'if (t_smp0) { g_spec_timing.sample += ggml_time_us() - t_smp0; }',
         '                ','                span63r6("verify",verify6,spec_i_batch.size());','verify6')
    # Opt-in only. Do not enable dictionary, clone skipping, replay or sampling changes.
    edit('q4r_nano36_active=false, q4r_nano60_active=false;', 'q4r_nano36_active=false, q4r_nano60_active=false, split_width63r6=false;')
    anchor='        if (nano33) SRV_INF("Q4R_NANO60 active='
    edit(anchor,r'''        char ft6[16]={};
        const bool pair6=nano33 && head && head!=model_tgt && q4r_family33(head)==q4r33::nano &&
                llama_model_n_layer_nextn(head)==1 && llama_model_n_layer_nextn(model_tgt)==0 &&
                llama_model_n_embd_out(head)==llama_model_n_embd_out(model_tgt) &&
                llama_model_meta_val_str(head,"general.file_type",ft6,sizeof(ft6))==1 && !std::strcmp(ft6,"7");
        const bool ask6=q4r63::flag("Q4R_SPLIT_WIDTH63R6");
        split_width63r6=ask6 && pair6 && q4r63::enabled() && nano61_on && q4r_nano60::enabled() &&
                pure28 && mtp_only && owner35 && !q4r_dual && !params_base.speculative.has_synth() &&
                params_base.n_parallel==1 && params_base.n_gpu_layers!=0 && nano61_bounds && nano61_profile &&
                nano61_controls && nano61_overrides && q4r_nano62::table_opt_in() &&
                max26<=3 && draft28.n_max<=3 && llama_n_rs_seq(ctx_tgt)>=max26;
        if (nano33 && q4r63::trace()) SRV_INF("Q4R_WIDTH63R6 split_q8=%d requested=%d admitted=%d\n",
                int(pair6),int(ask6),int(split_width63r6));
''' + anchor)
    # Share the tested timing learner and ceilings, never its other runtime policies.
    lo=s.index('    void q4r_single_reset(')
    hi=s.index('            int selected=q4r_nano60::choose',lo)
    if s[lo:hi].count('q4r_nano60_active')!=6:
        raise ValueError('timing controller drift')
    s=s[:lo]+s[lo:hi].replace('q4r_nano60_active','(q4r_nano60_active || split_width63r6)')+s[hi:]
    edit('(q4r_nano60_active && (!q4r_nano62::enabled() || !changed39) && slots.front().task',
         '((q4r_nano60_active || split_width63r6) && (!q4r_nano62::enabled() || !changed39) && slots.front().task')
    edit('const int d_max = q4r_nano60_active && !wide34', 'const int d_max = (q4r_nano60_active || split_width63r6) && !wide34')
    edit('(q4r_auto_active26 || q4r_nano60_active) && d_max < 2',
         '(q4r_auto_active26 || q4r_nano60_active || split_width63r6) && d_max < 2')
    edit('if(lk.enabled && slot.spec_sampling && (d_max<=3 || lk.copy42.limit)',
         'if(!split_width63r6 && lk.enabled && slot.spec_sampling && (d_max<=3 || lk.copy42.limit)')
    edit('q4r_nano60_active ? "bounded" : "controller_denied"',
         'q4r_nano60_active ? "bounded" : split_width63r6 ? "split_eligible" : "controller_denied"')
    path.write_bytes(s.replace('\n','\r\n').encode())
