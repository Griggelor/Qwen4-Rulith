"""Stage the Muse-only width controller over the Test42 server."""
from pathlib import Path

SERVER = 'tools/server/server-context.cpp'
HEADER = 'tools/server/draft42.h'


def stage(root: Path):
    root = Path(root)
    path = root / SERVER
    source = path.read_text(encoding='utf-8')
    changes = [('#include "muse39.h"', '#include "muse39.h"\n#include "draft42.h"'),
               ('    muse39::policy muse39_width;', '    muse42_switch muse39_width;'),
               ('                    muse39_width.reset(slot.task->id,', '''                    muse39_width.enabled = q4r_feature_on(true, q4r_env_state("Q4R_PROFILE"), q4r_env_state("Q4R_DRAFT42"));
                    static bool logged42 = false;
                    if (!logged42) {
                        logged42 = true;
                        SLT_INF(slot, "Q4R_DRAFT42 schema=1 active=%d\\n", int(muse39_width.enabled));
                    }
                    muse39_width.reset(slot.task->id,'''),
               ('                        int(n_draft)<=muse39_round_width && !llama_vocab_is_eog(vocab, accepted.back())) {',
                '                        int(n_draft)<=muse39_round_width && (!muse39_width.enabled || int(n_draft)==muse39_round_width) && !llama_vocab_is_eog(vocab, accepted.back())) {'),
               ('                    const auto & arm39 = muse39_width.a[muse39_round_width];',
                '                    const int samples42 = muse39_width.samples(muse39_round_width);'),
               ('                                arm39.n, muse39_width.baseline()*1000.);',
                '                                samples42, muse39_width.baseline()*1000.);')]
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError('Muse Test42 anchor drift: ' + old)
        source = source.replace(old, new, 1)
    dest = root / HEADER
    if dest.exists():
        raise ValueError('draft42 header already exists')
    header = Path(__file__).with_name('draft42.h').read_bytes()
    dest.write_bytes(header)
    path.write_text(source, encoding='utf-8', newline='')
    return [SERVER, HEADER]
