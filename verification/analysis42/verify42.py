"""Extract production sampler loops and rollback arithmetic. No device or model required."""
from pathlib import Path
import tempfile
import subprocess
import sys


def main(root, compiler, extra):
    sampling=(root/'common/sampling.cpp').read_text(encoding='utf-8')
    server=(root/'tools/server/server-context.cpp').read_text(encoding='utf-8')

    def between(s,left,right):
        if s.count(left)!=1:
            raise ValueError('ambiguous start '+left)
        i=s.index(left)
        return s[i:s.index(right,i)]

    exact=between(sampling,'std::vector<llama_token> common_sampler_sample_and_accept_n(struct common_sampler * gsmpl, struct llama_context * ctx, const std::vector<int> & idxs,',
                  '\n}\n')
    exact=exact[exact.index('    size_t i = 0;'):]
    funcs=between(sampling,'static size_t spec_draw(', 'llama_token common_sampler_spec_draw_q(')
    funcs+=between(sampling,'static size_t spec_select(', '// STRIX_SPEC_SAMPLING_STATS=1')
    funcs+=between(sampling,'std::vector<llama_token> common_sampler_sample_and_accept_n_spec30(',
                   'uint32_t common_sampler_get_seed(')
    route=between(server, '                const bool use_spec = synth_probs.empty()', '                // drafters that fill')
    restore=between(server,'                for (size_t i = 0; i + 1 < accepted.size(); ++i) {',
                    '                // check for partial draft acceptance')
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        for key,data in [('exact',exact),('funcs',funcs),('route',route),('restore',restore)]:
            (path/(key+'.inc')).write_text(data,encoding='utf-8')
        exe=path/'verify42.exe'
        subprocess.run([compiler,'-std=c++17','-O2','-Wall','-Wextra','-Werror',*extra,
                        '-I'+d,str(Path(__file__).with_suffix('.cpp')),'-o',str(exe)],check=True)
        subprocess.run([str(exe)],check=True)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3:])
