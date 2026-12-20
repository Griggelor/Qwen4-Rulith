"""Preserve upstream cache ownership and instrument the final LCP decision."""
from pathlib import Path

HERE = Path(__file__).resolve().parent

def apply(src):
    server = src / 'tools/server/server-context.cpp'
    target = server.with_name('prefix40.h')
    main = server.with_name('server.cpp')
    s = server.read_text(encoding='utf-8')
    def edit(old, new, n=1):
        nonlocal s
        if s.count(old) != n:
            raise ValueError(f'Prefix anchor {old!r} occurs {s.count(old)} times')
        s = s.replace(old,new)
    if target.exists():
        raise ValueError('prefix40.h collision')
    edit('#include "muse39.h"', '#include "muse39.h"\n#include "prefix40.h"')
    edit('    bool q4r_nano_short36=false, q4r_nano36_active=false;', '''    bool q4r_text40=false, q4r_profile40=false;
    bool q4r_nano_short36=false, q4r_nano36_active=false;''')
    edit('        q4r_nano36_active=nano33;',r'''        q4r_nano36_active=nano33;
        char arch40[32]{};
        const bool muse40 = model_tgt &&
            llama_model_meta_val_str(model_tgt, "general.architecture", arch40, sizeof(arch40)) > 0 &&
            std::strcmp(arch40, "muse-glimmer") == 0;
        q4r_profile40 = (nano33 || muse40) && params_base.n_parallel == 1 && !has_mmproj;
        q4r_text40 = q4r_feature_on(q4r_profile40, master, q4r_env_state("Q4R_PREFIX40"));
        if (q4r_profile40) {
            SRV_INF("Q4R_CONTEXT40 model=%s prefix=%d\n", muse40 ? "muse" : "nano", int(q4r_text40));
        }''')
    for a,b,n in [('s.prompt.tokens','tokens',1),('s.task->tokens','task.tokens',1),
                  ('slot.prompt.tokens','task.tokens',2),('tokens','task.tokens',1),('ct','pt',1)]:
        edit(f'{a}.get_common_prefix({b})', f'q4r40::prefix({a}, {b}, q4r_text40)', n)
    edit('                        int n_past = 0;', '''                        int n_past = 0;
                        const size_t resident40 = slot.prompt.tokens.size();
                        int64_t common40 = -1, scan40_us = 0;''')
    edit('                                n_past = slot.prompt.tokens.get_common_prefix(input_tokens);',
         '''                                const int64_t begin40 = q4r_profile40 ? ggml_time_us() : 0;
                                n_past = q4r40::prefix(slot.prompt.tokens, input_tokens, q4r_text40);
                                common40 = n_past;
                                if (q4r_profile40) scan40_us = ggml_time_us() - begin40;''')
    edit('                        slot.stats.n_prompt_cached    = n_past;', r'''                        if (q4r_profile40) {
                            SLT_INF(slot, "Q4R_PREFIX40 enabled=%d text=%d resident=%llu input=%llu common=%lld reused=%d scan_us=%lld\n",
                                int(q4r_text40), int(!slot.prompt.tokens.has_mtmd && !input_tokens.has_mtmd),
                                (unsigned long long)resident40, (unsigned long long)input_tokens.size(),
                                (long long)common40, n_past, (long long)scan40_us);
                        }
                        slot.stats.n_prompt_cached    = n_past;''')
    entry = main.read_text(encoding='utf-8')
    anchor = '        const bool want=nano39 && read("Q4R_NANO_MMB39","gfx1151")==1;'
    if entry.count(anchor) != 1:
        raise ValueError('server defaults drift')
    # Only the ordinary, identical MMQ pair gets a default on a matched Muse
    # test profile. Alternate tile widths and arithmetic require explicit opt-in.
    entry = entry.replace(anchor, r'''        if (!set_default("Q4R_MUSE40_PAIR",muse39)) {
            SRV_ERR("%s","Q4R_PREFILL40 could not apply the pair setting\n");
            return false;
        }
        SRV_INF("Q4R_PREFILL40 muse=%d nano=%d pair=%d store=%d g5_up=%d g5_down=%d n5=%d gdp=%d trace=%d\n",
                int(muse39), int(nano39), int(read("Q4R_MUSE40_PAIR","1")==1),
                int(read("Q4R_MUSE_STORE39","1")==1), int(std::getenv("Q4R_G5_UP")!=nullptr),
                int(std::getenv("Q4R_G5_DOWN")!=nullptr), int(std::getenv("Q4R_N5_MXFP4")!=nullptr),
                int(read("Q4R_NANO_GDP40","gfx1151")==1), int(read("Q4R_GPU_TRACE39","1")==1));
''' + anchor)
    target.write_bytes((HERE / target.name).read_bytes().replace(b'\r\n',b'\n'))
    server.write_bytes(s.encode())
    main.write_bytes(entry.encode())
    return [p.relative_to(src).as_posix() for p in (target,server,main)]
