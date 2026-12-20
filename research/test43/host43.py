"""Limit implicit cache growth and report numeric process snapshots only."""
from pathlib import Path


def stage(root):
    server = 'tools/server/server-context.cpp'
    header = 'tools/server/host43.h'
    original = (root / server).read_text(encoding='utf-8')
    patched = original

    def change(a, b):
        nonlocal patched
        if patched.count(a) != 1:
            raise ValueError('host43 anchor drift: ' + a[:70])
        patched = patched.replace(a, b, 1)

    change('#include <windows.h>\n#endif\n\n#include <array>',
           '#include <windows.h>\n#endif\n#include "host43.h"\n\n#include <array>')
    change('struct server_slot {\n    int id;', '''struct server_slot {
    int id;
    bool trace_host43 = false;
    void sample_host43(const char * phase) const {
        if (!trace_host43) return;
        uint64_t bytes = 0;
        int n = 0;
        for (const auto & c : prompt.checkpoints) {
            if (!c.data_tgt.empty()) {
                bytes += c.size();
                ++n;
            }
        }
        q4r_host43::emit(phase, bytes, n);
    }''')
    change('    bool q4r_text40=false, q4r_profile40=false;',
           '    bool q4r_text40=false, q4r_profile40=false;\n    bool budget43=false, trace43=false;')
    anchor = '        // decision requests rarely repeat a state, the prompt cache is opt-in for decision models'
    change(anchor, '''        budget43 = q4r_feature_on(q4r_profile40 && !params_base.embedding && params_base.n_gpu_layers!=0,
                q4r_env_state("Q4R_PROFILE"), q4r_env_state("Q4R_CACHE43"));
        trace43 = q4r_profile40 && strixllama_spec_timing::runtime_log() &&
                q4r_feature_on(true, q4r_env_state("Q4R_PROFILE"), q4r_env_state("Q4R_HOST43"));
        const int ram_before43 = params_base.cache_ram_mib;
        params_base.cache_ram_mib = q4r_host43::cache_mib(ram_before43, params_base.cache_ram_explicit, budget43);
        if (trace43) {
            SRV_INF("Q4R_CACHE43 schema=1 active=%d requested=%d effective=%d explicit=%d ckpt_auto=%d\\n",
                    int(budget43), ram_before43, params_base.cache_ram_mib, int(params_base.cache_ram_explicit),
                    int(budget43 && !getenv("STRIX_CKPT_BUDGET")));
            q4r_host43::emit("ready", 0, 0);
        }

''' + anchor)
    change('            static const int budget = getenv("STRIX_CKPT_BUDGET") ? atoi(getenv("STRIX_CKPT_BUDGET")) : 24;',
           '''            uint64_t largest43 = 0;
            if (budget43) {
                for (const auto & c : ckpts) {
                    if (!c.data_tgt.empty()) largest43 = std::max<uint64_t>(largest43, c.size());
                }
            }
            const int budget = q4r_host43::budget(largest43, budget43, getenv("STRIX_CKPT_BUDGET"));''')
    change('                        slot.stats.update_prompt_start();\n\n                        slot.state = SLOT_STATE_PROCESSING_PROMPT;',
           '''                        slot.stats.update_prompt_start();
                        slot.trace_host43 = trace43;
                        slot.sample_host43("prompt");

                        slot.state = SLOT_STATE_PROCESSING_PROMPT;''')
    anchor = '        // stash the draft\'s speculative state with the checkpoint\n        common_speculative_get_state(spec.get(), slot.id, cur.data_spec);'
    change(anchor, anchor + '\n        slot.sample_host43("checkpoint");')
    change('                slot.stats.update_prompt_last();\n                slot.t_print_last = t_now;',
           '                slot.stats.update_prompt_last();\n                slot.sample_host43("first");\n                slot.t_print_last = t_now;')
    change('            const auto & lk=lookup32;\n            if (rounds36.on)',
           '            sample_host43("end");\n            const auto & lk=lookup32;\n            if (rounds36.on)')
    target = root / header
    if target.exists():
        raise ValueError('host43 header collision')
    target.write_bytes(Path(__file__).with_name('host43.h').read_bytes().replace(b'\r\n', b'\n'))
    (root / server).write_bytes(patched.encode())
    return [server, header]
