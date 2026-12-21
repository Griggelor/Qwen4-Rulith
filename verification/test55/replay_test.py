#!/usr/bin/env python3
"""Compile the server's replay helper with an instrumented sampler."""
from pathlib import Path
import subprocess
import tempfile

import sys
root = Path(sys.argv[1]).resolve()
source = (root / 'tools/server/server-context.cpp').read_text()
start = source.index('static std::vector<llama_token> server_accept_replay(')
end = source.index('\n// synthetic draft verification', start)
helper = source[start:end]
harness = r'''
#include <cassert>
#include <vector>
using llama_token = int;
using llama_tokens = std::vector<int>;
#define GGML_ASSERT(x) assert(x)
struct common_sampler { int samples = 0; std::vector<int> accepted; std::vector<bool> grammar; };
struct llama_context {};
llama_token common_sampler_sample(common_sampler * s, llama_context *, int) { ++s->samples; return 42; }
void common_sampler_accept(common_sampler * s, llama_token t, bool grammar) { s->accepted.push_back(t); s->grammar.push_back(grammar); }
'''+helper+r'''
int main() {
    llama_context ctx;
    for (bool native : {false, true}) for (bool synthetic : {false, true}) {
        if (native && synthetic) continue;
        for (auto draft : {llama_tokens{99}, llama_tokens{7,99}, llama_tokens{7,8,99}}) {
            common_sampler s;
            std::vector<int32_t> idx(draft.size());
            auto out = server_accept_replay(&s, &ctx, idx, draft, true, native, synthetic);
            assert(out == draft && s.accepted == draft);
            assert(s.samples == (native ? 0 : (int) draft.size()));
            for (size_t i = 0; i < draft.size(); ++i)
                assert(s.grammar[i] == (!synthetic || i + 1 == draft.size()));
        }
    }
    common_sampler s;
    auto out = server_accept_replay(&s, &ctx, {0, 1, 2}, {7, 8});
    assert((out == llama_tokens{7,8,42}) && s.samples == 3);
}
'''
# Check the actual server wiring as well as running the extracted helper.
assert 'spec_draft.size() - (terminal_replay ? 1 : 0)' in source
assert 'slot.spec_draft.size() + (terminal_replay ? 0 : 1) - accepted.size()' in source
assert 'if (slot.spec_is_replay) {\n                            SLT_ERR' in source
assert 'cancel replay: draft=' in source
with tempfile.TemporaryDirectory() as d:
    cpp = Path(d) / 'test.cpp'
    cpp.write_text('#include <cstddef>\n#include <cstdint>\nusing std::size_t;\n' + harness)
    exe = Path(d) / 'test'
    subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror', str(cpp), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print('replay helper regression: PASS')
