"""Promote the bounded split-head timing controller, with opt-out and no sampler changes."""

ADMISSION = r'''        // A missing legacy flag permits Test66 auto mode. An explicit 0
        // or malformed value still vetoes it. Keep the old opt-in for A/B.
        const bool automatic66=split_fast64 && q4r63::flag("Q4R_TEST66",true) &&
                q4r63::flag("Q4R_SPLIT_WIDTH66",true) && q4r63::flag("Q4R_PERF_AUTO",true) &&
                !std::getenv("Q4R_SPLIT_WIDTH63R6") &&
                (ctx_tgt_seq_rm_type==COMMON_CONTEXT_SEQ_RM_TYPE_RS ||
                 ctx_tgt_seq_rm_type==COMMON_CONTEXT_SEQ_RM_TYPE_PART);
        const bool ask6=automatic66 || q4r63::flag("Q4R_SPLIT_WIDTH63R6");'''

REQUEST = r'''                // Decide once per task. Media timing uses the ordinary model
                // path, with no change to history, replay or image processing.
                if (split_width63r6) {
                    const unsigned media66=input55 | media55.reused;
                    slot.width_ok66=(media66==0 || (media66==q4r55::image && q4r_projector37 &&
                            q4r63::flag("Q4R_EXPERIMENTAL_MTP_VISION_ADAPT",true))) &&
                            !slot.media_suspend55 && !slot.audio_stream && lora_get_enabled_ids(slot.lora).empty() &&
                            cfg45.seed==LLAMA_DEFAULT_SEED && !cfg45.backend_sampling &&
                            std::isfinite(cfg45.temp) && (cfg45.temp==0.f || (cfg45.temp>0.f && slot.spec_sampling)) &&
                            task.type==SERVER_TASK_TYPE_COMPLETION && !task.is_child() && !task.is_parent() &&
                            task.params.n_cmpl==1;
                    if (q4r63::trace()) SLT_INF(slot,
                        "Q4R_WIDTH66 req=%d eligible=%d media=%u sampled=%d seeded=%d\n",
                        int(task.id),int(slot.width_ok66),media66,int(slot.spec_sampling),int(cfg45.seed!=LLAMA_DEFAULT_SEED));
                }'''


def apply(s: str) -> str:
    def edit(old, new):
        nonlocal s
        if s.count(old) != 1:
            raise ValueError(f'width66 source drift: {old[:90]}')
        s = s.replace(old, new)

    edit('        const bool ask6=q4r63::flag("Q4R_SPLIT_WIDTH63R6");', ADMISSION)
    anchor = '        if (nano33 && q4r63::trace()) SRV_INF("Q4R_WIDTH63R6'
    edit(anchor, r'''        if (nano33) SRV_INF("Q4R_WIDTH66 split_q8=%d auto=%d admitted=%d rollback=%u fixed=%d\n",
                int(pair6),int(automatic66),int(split_width63r6),llama_n_rs_seq(ctx_tgt),q4r_nano60::fixed());
''' + anchor)
    edit('    bool media_suspend55 = false;', '    bool width_ok66 = false;\n    bool media_suspend55 = false;')
    edit('        media_suspend55 = false;', '        width_ok66 = false;\n        media_suspend55 = false;')
    anchor = '                slot.media_suspend55=media55.suspend;'
    edit(anchor, anchor + '\n' + REQUEST)
    edit('((q4r_nano60_active || split_width63r6) && (!q4r_nano62::enabled() || !changed39) && slots.front().task',
         '''((q4r_nano60_active ||
                    (split_width63r6 && slots.front().width_ok66 && !slots.front().repeat61_tainted)) &&
                    (!q4r_nano62::enabled() || !changed39) && slots.front().task''')
    return s
