"""Stage request-local, reversible Muse/Nano proposal suspension over Test42/43."""
from pathlib import Path

SERVER = 'tools/server/server-context.cpp'
HEADER = 'tools/server/pause43.h'


def stage(root: Path):
    root = Path(root)
    path = root / SERVER
    source = path.read_text(encoding='utf-8')
    changes = [
        ('#include "draft42.h"', '#include "draft42.h"\n#include "pause43.h"'),
        ('    bool spec_is_replay = false;', '    q4r_pause43 pause43;\n    bool pause43_round = false;\n    bool spec_is_replay = false;'),
        ('        spec_is_replay = false;\n        ple_announced', '        pause43 = {};\n        pause43_round = false;\n        spec_is_replay = false;\n        ple_announced'),
        ('            generating.push_back(&slot);', '            generating.push_back(&slot);\n            slot.pause43_round = false;'),
        ('                        drafting.push_back(&slot);', '''                        // Keep dictionary proposals ahead of the pause; process() still catches
                        // the draft context up on every committed target batch.
                        auto & dp43 = common_speculative_get_draft_params(spec.get(), slot.id);
                        const bool eligible43 = slots.size()==1 && n_gen==1 && !q4r_dual && spec_adapt_on() &&
                                !slot.spec_is_replay && !slot.prompt.tokens.has_mtmd && !slot.audio_stream &&
                                slot.spec_sampling && slot.task && slot.task->type == SERVER_TASK_TYPE_COMPLETION &&
                                slot.task->params.sampling.seed==LLAMA_DEFAULT_SEED &&
                                (q4r_muse36 || (q4r_nano36_active && common_speculative_q4r_pure_mtp(spec.get()))) &&
                                q4r_feature_on(true,q4r_env_state("Q4R_PROFILE"),q4r_env_state("Q4R_PAUSE43"));
                        const bool copy43 = dp43.muse_chat39 || (slot.spec_sampling && slot.spec_sample.width32 > 0);
                        slot.pause43_round = eligible43 && !copy43;
                        if (eligible43 && !slot.pause43.allow(copy43)) {
                            dp43.drafting = false;
                            spec_adapt.t_d = -1;
                            muse39_round_width = 0;
                        } else {
                            drafting.push_back(&slot);
                        }'''),
        ('                common_speculative_accept(spec.get(), slot.id, accepted.size() - 1);', '''                if (slot.pause43_round && !slot.spec_is_replay &&
                        !slot.chat37.active(slot.lookup32).width) {
                    slot.pause43.observe(int(n_draft), int(accepted.size())-1);
                }
                common_speculative_accept(spec.get(), slot.id, accepted.size() - 1);'''),
        ('    void send_final_response(server_slot & slot) {', '''    void send_final_response(server_slot & slot) {
        if (slot.pause43.active) {
            const auto & p43 = slot.pause43;
            SLT_INF(slot, "Q4R_PAUSE43 schema=1 offered=%llu first=%llu pauses=%llu skipped=%llu probes=%llu copies=%llu remaining=%d\\n",
                    (unsigned long long)p43.offered, (unsigned long long)p43.accepted_first,
                    (unsigned long long)p43.pauses, (unsigned long long)p43.skipped,
                    (unsigned long long)p43.probes, (unsigned long long)p43.copies, p43.remaining);
        }'''),
    ]
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError('pause43 anchor drift: ' + old)
        source = source.replace(old, new, 1)
    dest = root / HEADER
    if dest.exists():
        raise ValueError('pause43 header already exists')
    dest.write_bytes(Path(__file__).with_name('pause43.h').read_bytes().replace(b'\r\n', b'\n'))
    path.write_text(source, encoding='utf-8', newline='')
    return [SERVER, HEADER]
