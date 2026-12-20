"""Run the staged request, width and proposal selection against controlled slot fixtures."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile


def main(root, compiler, extra):
    srv = root/'tools/server'
    source = (srv/'server-context.cpp').read_text(encoding='utf-8')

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
        'choose': part('                        auto & lk=slot.lookup32;\n                        if(lk.enabled',
                       '\n                    }\n                }\n            }\n        }\n        const int n_draft_limit'),
        'copy': part('                            auto & lk=slot.chat37.active(slot.lookup32);\n                            if(lk.width<0',
                     '                            slot.live30='),
        'muse': part('                        if (q4r_muse36 && slot.lookup32.enabled && !slot.spec_is_replay &&',
                     '                        drafting.push_back(&slot);'),
    }
    env = {k:v for k,v in os.environ.items() if not k.startswith(('Q4R_', 'STRIX_'))}
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)
        for k, v in blocks.items():
            (path/(k+'.inc')).write_text(v, encoding='utf-8')
        exe = path/'integration42.exe'
        subprocess.run([compiler,'-std=c++17','-O2','-Wall','-Wextra','-Werror',*extra,
                        '-I'+d,'-I'+str(srv),'-I'+str(root/'common'),
                        str(Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
        for key, value in [('DEFAULT','1'),('Q4R_COPY42','0'),('Q4R_COPY42','invalid'),
                           ('Q4R_COPY42_MAX','2'),('Q4R_COPY42_MAX','5'),('Q4R_COPY42_MAX','8')]:
            subprocess.run([str(exe)], env=dict(env,**{key:value}), check=True)
    print('PASS: server selection, three families, six configurations, ceilings and negative controls')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3:])
