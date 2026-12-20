"""Run extracted server expressions and both production sampler loops on the host."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main(root, compiler, extra):
    # MS CRT annotates the ISO C getenv API as deprecated. Match the engine
    # headers for this single-threaded host fixture, keeping -Werror.
    if os.name == 'nt':
        extra = ['-D_CRT_SECURE_NO_WARNINGS', *extra]
    srv = root/'tools/server'
    source = (srv/'server-context.cpp').read_text(encoding='utf-8')
    previous = Path(__file__).resolve().parents[1]/'analysis42'

    def part(left, right):
        if source.count(left) != 1:
            raise ValueError('ambiguous start '+left)
        i = source.index(left)
        return source[i:source.index(right, i)]+'\n'

    blocks = {
        'helpers': part('    static int q4r_env_state(', '    static q4r33::family q4r_family33'),
        'lookup': part('struct q4r_lookup32 {', 'struct server_slot {'),
        'admit': part('                    const bool allow42=', '                    if (q4r_auto_active26 || allow42) {'),
        'muse_admit': part('                    const auto & cfg39 = task.params.sampling;', '                    if (strixllama_spec_timing::runtime_log())'),
        'enable': part('                if (slot.lookup32.enabled && (q4r_muse36 || slot.flash41.active ||', '\n            }\n        } else {'),
        'capacity': part('        const auto copy_limit42=', '        int n_draft_cap         = INT_MAX;'),
        'choose': part('                    if (d_max >= 2 || (d_max==1', '\n                }\n            }\n        }\n        const int n_draft_limit'),
        'copy': part('                            auto & lk=slot.chat37.active(slot.lookup32);\n                            if(lk.width<0',
                     '                            slot.live30='),
        'muse': part('                        if (q4r_muse36 && slot.lookup32.enabled && !slot.spec_is_replay &&',
                     '\n                        }\n')+'}\n',
    }
    context=(root/'src/llama-context.cpp').read_text(encoding='utf-8')
    speculative=(root/'common/speculative.cpp').read_text(encoding='utf-8')
    for key, text, left, right in [
        ('reserve',context,'    cparams.n_rs_seq = params.n_rs_seq;', '    if (model.arch == LLM_ARCH_NEMOCHONK && cparams.n_rs_seq)'),
        ('outputs',context,'    if (copy_rows43) {','    // Initialize backend samplers'),
        ('mtp',speculative,'        if (n_seq==1 && dparams.size()==1 && dparams[0].drafting && dparams[0].sample &&','        batch.clear();'),
        ('museoffer',speculative,'        if (q4r_muse35 && n_seq == 1 && dparams.size() == 1 && dparams[0].muse_chat39)', '        // build one batch'),
    ]:
        if text.count(left)!=1:
            raise ValueError('ambiguous start '+left)
        i=text.index(left)
        blocks[key]=text[i:text.index(right,i)]
    # Reuse the Test42 model doubles, adapting only input control and expected values.
    fixture = (previous/'integration42.cpp').read_text(encoding='utf-8').split('int main()')[0]
    for old,new in [
        ('#include "copy42.h"', '#include "copy42.h"\n#include "copy43.h"'),
        ('struct server_slot {','struct server_slot {\n    bool has_budget() const { return true; }'),
        ('static unsigned llama_n_batch', '''static unsigned llama_n_ctx_seq(llama_context *) { return 2048; }
static unsigned llama_copy43_outputs(llama_context *) { return 8; }
static unsigned llama_n_batch'''),
        ('spec->n_max<=before42','spec->n_max<=7'),
        ('    int n_draft_cap=d_max','    bool q4r_single=true;\n    int n_draft_cap=d_max'),
        ('const bool q4r_single=true, bounded36=false;', 'const bool bounded36=false;'),
    ]:
        if fixture.count(old)!=1:
            raise ValueError('fixture drift: '+old)
        fixture = fixture.replace(old,new)
    fixture += Path(__file__).with_suffix('.cpp').read_text(encoding='utf-8')
    env = {k:v for k,v in os.environ.items() if not k.startswith(('Q4R_', 'STRIX_'))}
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)
        for k, v in blocks.items():
            (path/(k+'.inc')).write_text(v, encoding='utf-8')
        (path/'copy43.cpp').write_text(fixture, encoding='utf-8')
        exe = path/'copy43.exe'
        subprocess.run([compiler,'-std=c++17','-O2','-Wall','-Wextra','-Werror',*extra,
                        '-I'+d,'-I'+str(srv),'-I'+str(root/'common'),
                        str(path/'copy43.cpp'),'-o',str(exe)],check=True)
        for key, value, expected in [('DEFAULT','1',7),('Q4R_COPY43','0',0),('Q4R_COPY43','yes',0),
                                     ('Q4R_COPY43_MAX','2',2),('Q4R_COPY43_MAX','5',5),
                                     ('Q4R_COPY42_MAX','4',4),('Q4R_COPY43_MAX','8',0),
                                     ('Q4R_COPY42','0',0),('Q4R_LOOKUP32','0',0)]:
            subprocess.run([str(exe),str(expected)], env=dict(env,**{key:value}), check=True)
    subprocess.run([sys.executable,str(previous/'verify42.py'),str(root),compiler,*extra],check=True)
    print('PASS: copy43 host selections, controls, limits and sampler fixtures')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3:])
