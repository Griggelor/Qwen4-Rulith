"""Exercise staged server expressions in a CPU fixture, without an LLM or HIP."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

def main(root, compiler, extra):
    srv=root/'tools/server'
    source=(srv/'server-context.cpp').read_text(encoding='utf-8')
    def part(left,right):
        if source.count(left)!=1:
            raise ValueError('ambiguous start '+left)
        i=source.index(left)
        return source[i:source.index(right,i)]+'\n'
    blocks={
        'helpers':part('    static int q4r_env_state(', '    static q4r33::family q4r_family33'),
        'lookup':part('struct q4r_lookup32 {', 'struct server_slot {'),
        'family':part('        q4r_flash41 = q4r_auto_active26', '        char arch40['),
        'admit':part('                    if (q4r_flash41) {','                    if (q4r_auto_active26) {'),
        'choose':part('                        auto & lk=slot.lookup32;\n                        if(lk.enabled',
                      '\n                    }\n                }\n            }\n        }\n        const int n_draft_limit'),
        'copy':part('                            auto & lk=slot.chat37.active(slot.lookup32);\n                            if(lk.width<0',
                    '                            slot.live30='),
    }
    env={k:v for k,v in os.environ.items() if not k.startswith('Q4R_')}
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        for k,v in blocks.items():
            (path/(k+'.inc')).write_text(v,encoding='utf-8')
        exe=path/'integration41.exe'
        subprocess.run([compiler,'-std=c++17','-O2','-Wall','-Wextra','-Werror',*extra,
                        '-I'+d,'-I'+str(srv),'-I'+str(root/'common'),
                        str(Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
        for key in ('DEFAULT','Q4R_FLASH_CHAT41','Q4R_PROFILE','Q4R_FLASH_LEX41',
                    'Q4R_FLASH_PHRASE41','Q4R_FLASH_SUFFIX41'):
            for state in (['1'] if key=='DEFAULT' else ['0','invalid']):
                subprocess.run([str(exe),key],env=dict(env,**{key:state}),check=True)
    print('PASS: 11 configurations of staged Flash admission, choice and MTP copy')

if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3:])
