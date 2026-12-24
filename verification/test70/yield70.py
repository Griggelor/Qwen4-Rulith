"""Inject Test70 copy windows and measured-yield guidance into Test69."""
from pathlib import Path

here = Path(__file__).resolve().parent


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('yield70 source drift: ' + old[:65])
    return text.replace(old, new)


def patch(text):
    """Apply before the remaining Test70 server patches, LF source in and out."""
    s = text
    a = 'namespace q4r66 {\n\n// Request-local, owned token IDs.'
    s = once(s, a, 'namespace q4r66 {\n\n' +
             (here/'yield70.inc').read_text(encoding='utf-8') +
             '\n// Request-local, owned token IDs.')
    a = 'struct dictionary {\n    int match = 0;'
    s = once(s, a, a+'\n    policy70 yield70;')
    a = '        heads.clear();\n        history.clear();'
    s = once(s, a, '        yield70={};\n'+a)
    a = '                int & best_len,uint64_t & skips) const {'
    s = once(s, a, '                int & best_len,uint64_t & skips,uint32_t *source70=nullptr) const {')
    a = '        for (int i = 0; i < width; ++i) out[i] = at(best + i).id;'
    s = once(s, a, '        if (source70) *source70=best;\n'+a)
    a = '        const int width=query67(nullptr,0,out,limit,match,collisions);'
    s = once(s, a, '''        int width=yield70.resume(out,limit,match,tokens,cuts,[&](int i){return back67(i);});
        if (!width) {
            uint32_t source70=0;
            width=query67(nullptr,0,out,limit,match,collisions,&source70);
            if (yield70.enabled && width && match>=8)
                yield70.prepare(width,match,source70,end-uint32_t(match),tokens,cuts,
                    [&](uint32_t i){return at(i).id;});
        }''')
    a = '                timings68.report(int(task->id));'
    s = once(s, a, a+'''
                if (q4r63::flag("Q4R_YIELD70")) d.yield70.report(int(task->id));''')
    a = '                        auto & m=slot.mix67;\n                        const char * after67='
    s = once(s, a, '''                        slot.dict66.index.yield70.enabled=!lk.shadow && slot.width_ok66 &&
                            split_width63r6 && spec_adapt_on() && q4r63::flag("Q4R_TEST70",true) &&
                            q4r63::flag("Q4R_TEST69",true) && q4r63::flag("Q4R_TEST68",true) &&
                            q4r63::flag("Q4R_TEST67",true) && q4r63::flag("Q4R_YIELD70") &&
                            !std::getenv("Q4R_COST67") && !std::getenv("Q4R_NANO60_WIDTH") &&
                            !q4r63::flag("Q4R_MIX67_SHADOW");
'''+a)
    a = '            slots.front().timings68.start=0;'
    s = once(s, a, a+'\n            slots.front().dict66.index.yield70.start=0;')
    a = '                auto & m=slot.mix67;\n                m.budget=limit;'
    s = once(s, a, '''                auto & y70=slot.dict66.index.yield70;
                if (y70.enabled && limit>0)
                    y70.begin(q4r67::cost::band(slot.prompt.tokens.size()),
                        slot.timings68.start ? slot.timings68.start : ggml_time_us());
'''+a)
    a = '                const int direct=slot.dict66.select(slot.lookup32,limit,[](){return ggml_time_us();});'
    s = once(s, a, '''                int direct=slot.dict66.select(slot.lookup32,limit,[](){return ggml_time_us();});
                if (y70.enabled && direct==5 && slot.dict66.index.match<8) {
                    const int cap70=std::min({3,n_draft_cap_sampled,user_cap,req39,init39,slot.get_n_draft_max()});
                    const auto & sa70=spec_adapt;
                    const int held70=sa70.left>0 && sa70.d_ng==1 && sa70.d<=cap70 &&
                            sa70.single_task==slot.task->id && sa70.nano38_cap==cap70 &&
                            sa70.single_band==q4r_nano38::band(slot.prompt.n_tokens()) ? sa70.d : 0;
                    direct=y70.direct(direct,slot.dict66.index.match,held70);
                    slot.lookup32.width=direct;
                    if (!direct) {
                        slot.lookup32.muse_start39=0;
                        --slot.lookup32.offers;
                        ++slot.dict66.skipped;
                        return 0;
                    }
                }''')
    a = '            int selected=q4r_nano60::choose(d_max,sa.d,sa.n[1],sa.ms[1],sa.tok[1]);'
    s = once(s, a, a+'''
            if (split_width63r6 && !q4r_nano60::fixed())
                selected=slots.front().dict66.index.yield70.choose(selected,d_max);''')
    a = '                if (slot.timings68.start && !slot.spec_is_replay) {'
    s = once(s, a, '''                auto & cost70=slot.dict66.index.yield70;
                if ((slot.timings68.start || cost70.start) && !slot.spec_is_replay) {''')
    a = '                    slot.timings68.finish(route68,int(n_draft),int(accepted.size())-1,ggml_time_us());'
    s = once(s, a, '''                    const auto end70=ggml_time_us();
                    if (cost70.start) cost70.finish(route68,int(n_draft),int(accepted.size())-1,
                        accepted.empty() ? -1 : int(accepted.back()),end70);
                    slot.timings68.finish(route68,int(n_draft),int(accepted.size())-1,end70);''')
    # Both context shift and full restore invalidate continuation and local learning.
    a = '                slot.mix67.invalidate();'
    if s.count(a) != 2:
        raise ValueError('yield70 invalidation drift')
    s = s.replace('                        slot.mix67.invalidate();',
                  '                        slot.dict66.index.yield70.clear();\n                        slot.mix67.invalidate();')
    s = once(s, '\n                slot.mix67.invalidate();',
             '\n                slot.dict66.index.yield70.clear();\n                slot.mix67.invalidate();')
    return s
