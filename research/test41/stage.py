"""Add Flash-only chat proposals to the checked Test40 source inventory."""
from pathlib import Path
import hashlib
import json
import sys

SERVER = 'tools/server/server-context.cpp'
HEADER = 'tools/server/flash41.h'
PIN = '62920ff576f32908d27f826fbd1a2a25e808023b40a13e9e853451941a15a1a1'

def patch(s):
    def edit(a, b):
        nonlocal s
        if s.count(a) != 1:
            raise ValueError('Test40 anchor drift: ' + a[:72])
        s = s.replace(a, b)

    edit('#include "tlar40.h"', '#include "tlar40.h"\n#include "flash41.h"')
    edit('    std::unique_ptr<tlar40::state> tlar40_shadow;',
         '    q4r41::history flash41;\n    std::unique_ptr<tlar40::state> tlar40_shadow;')
    edit('        tlar40_shadow.reset();', '        flash41={};\n        tlar40_shadow.reset();')
    edit('                slot.chat37={};', '                slot.flash41={};\n                slot.chat37={};')
    edit('    bool q4r_nano_short36=false,', '    bool q4r_flash41=false;\n    bool q4r_nano_short36=false,')
    edit('        q4r_nano36_active=nano33;', '''        q4r_nano36_active=nano33;
        q4r_flash41 = q4r_auto_active26 && match33 && flash26 && family33==q4r33::flash && pure28;''')
    # Preserve the Test32 sampled, pure MTP, proposal, placement and seed gates.
    # A loaded projector by itself does not imply the request contains media.
    anchor = '                    if (q4r_auto_active26) {\n                        SLT_INF(slot,"Q4R_RATE30'
    edit(anchor, '''                    if (q4r_flash41) {
                        auto & flash = slot.flash41;
                        flash.active = q4r41::admit(q4r_flash41,slot.lookup32.enabled,
                                slots.size()==1 && task.type==SERVER_TASK_TYPE_COMPLETION &&
                                !task.is_parent() && !task.is_child() && task.params.n_cmpl==1,
                                bool(slot.audio_stream),sp.seed==LLAMA_DEFAULT_SEED,
                                slot.spec_sampling && sp.temp>0.f && !sp.backend_sampling,
                                q4r_feature_on(true,master37,q4r_env_state("Q4R_FLASH_CHAT41")));
                        slot.lookup32.second36=q4r_feature_on(flash.active,master37,q4r_env_state("Q4R_FLASH_SUFFIX41"));
                        slot.chat37.use_lex=q4r_feature_on(flash.active,master37,q4r_env_state("Q4R_FLASH_LEX41"));
                        slot.chat37.use_echo=q4r_feature_on(flash.active,master37,q4r_env_state("Q4R_FLASH_PHRASE41"));
                        slot.rounds36.on=strixllama_spec_timing::runtime_log() && slot.lookup32.enabled;
                        SLT_INF(slot,"Q4R_FLASH_CHAT41 schema=1 active=%d lex=%d phrase=%d suffix=%d projector=%d shadow=%d\\n",
                                int(flash.active),int(slot.chat37.use_lex),int(slot.chat37.use_echo),
                                int(slot.lookup32.second36),int(q4r_projector37),int(shadow));
                    }
''' + anchor)
    edit('                    (q4r_muse36 || (q4r_nano36_active && q4r_auto_active26)) &&',
         '                    (slot.flash41.active || q4r_muse36 || (q4r_nano36_active && q4r_auto_active26)) &&')
    edit('                    !slot.task->tokens.has_mtmd && !slot.prompt.tokens.has_mtmd && !q4r_projector37 &&',
         '                    (slot.flash41.active || (!slot.task->tokens.has_mtmd && !slot.prompt.tokens.has_mtmd && !q4r_projector37)) &&')
    edit('q4r_muse36 ? "muse" : "nano", (unsigned long long)st40.searches,',
         'slot.flash41.active ? "flash" : q4r_muse36 ? "muse" : "nano", (unsigned long long)st40.searches,')
    edit('                slot.lookup32.invalidate();\n                slot.chat37.invalidate();',
         '                slot.flash41.invalidate();\n                slot.lookup32.invalidate();\n                slot.chat37.invalidate();')
    edit('                        if (q4r_muse36 && slot.lookup32.enabled) {\n                            slot.lookup32.invalidate();',
         '''                        if ((q4r_muse36 || slot.flash41.active) && slot.lookup32.enabled) {
                            slot.flash41.invalidate();
                            slot.lookup32.invalidate();''')
    edit('                        if (q4r_nano36_active) spec_adapt.t_d=-1;',
         '                        if (q4r_nano36_active || slot.flash41.active) spec_adapt.t_d=-1;')
    edit('                            int available=lk.find(slot.prompt.tokens,slot.sampled,d_max);',
         '''                            auto & flash = slot.flash41;
                            const int vocab41 = flash.active ? llama_vocab_n_tokens(vocab) : 0;
                            auto valid41 = [&](int t) {
                                return t>=0 && t<vocab41 && !llama_vocab_is_eog(vocab,t) && !llama_vocab_is_control(vocab,t);
                            };
                            int available=flash.active ?
                                    flash.find(slot.prompt.tokens,slot.sampled,d_max,valid41,lk,slot.chat37) :
                                    lk.find(slot.prompt.tokens,slot.sampled,d_max);''')
    edit('                                    !slot.prompt.tokens.has_mtmd && slot.task->params.sampling.seed==LLAMA_DEFAULT_SEED) {',
         '''                                    (!slot.prompt.tokens.has_mtmd || flash.active) &&
                                    slot.task->params.sampling.seed==LLAMA_DEFAULT_SEED) {''')
    # For Flash, the same validated view reaches all three active sources.
    edit('                                width=slot.chat37.fallback(slot.prompt.tokens,slot.sampled,d_max,baseline,sa.single_band,',
         '''                                if (flash.active) {
                                    if (flash.ids.size()==slot.prompt.tokens.size() && valid41(slot.sampled))
                                        width=slot.chat37.fallback(flash.ids,slot.sampled,d_max,baseline,sa.single_band,
                                                lk.shadow,[](int t) { return t>=0; });
                                } else width=slot.chat37.fallback(slot.prompt.tokens,slot.sampled,d_max,baseline,sa.single_band,''')
    anchor = '            if(lk.enabled && (chat37.use_lex || chat37.use_echo)) {'
    edit(anchor, '''            if (flash41.active) {
                SLT_INF(*this,"Q4R_FLASH_INDEX41 builds=%u visited=%zu media=%zu barriers=%zu\\n",
                    flash41.builds,flash41.visited,flash41.media,flash41.boundaries);
            }
''' + anchor)
    return s

def stage(root, prior):
    def record(name):
        path = root / name
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError('unsafe path ' + name)
        data = path.read_bytes()
        return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    files = prior['files'].copy()
    if prior['engine_commit'] != 'a789d30647934854d4c35743a88fe3278cea4937' or (
            hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest() != PIN):
        raise ValueError('Test40 inventory mismatch')
    for name, old in files.items():
        if record(name) != old:
            raise ValueError('Test40 file mismatch ' + name)
    out = patch((root / SERVER).read_text(encoding='utf-8'))
    with (root / HEADER).open('xb') as f:
        f.write(Path(__file__).with_name('flash41.h').read_text(encoding='utf-8').encode())
    (root / SERVER).write_bytes(out.encode())
    for name, old in list(files.items()):
        if name != SERVER and record(name) != old:
            raise ValueError('unexpected delta ' + name)
    files[SERVER] = record(SERVER)
    files[HEADER] = record(HEADER)
    return dict(prior, files=files, test41_delta=[HEADER,SERVER], test41_base_files_sha256=PIN,
                physical_gpu='NOT_RUN', release=False)

if __name__ == '__main__':
    data = stage(Path(sys.argv[1]).resolve(), json.loads(Path('work/source40.json').read_bytes()))
    with Path('work/source41.json').open('xb') as f:
        f.write((json.dumps(data,sort_keys=True,indent=2)+'\n').encode())
    print('Test41 stage PASS', data['test41_delta'])
