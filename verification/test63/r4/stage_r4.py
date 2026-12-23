"""Replay Test63 R3, then install the Nano pre-decode projection gate."""
import json, sys, shutil
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'r3'))
import stage_r3 as prev
from stage_r3 import parent
from portable import digest, require

def install(src):
    server=src/'tools/server'
    shutil.copyfile(here/'vision63r4.h',server/'vision63r4.h')
    path=server/'server-context.cpp'
    s=path.read_text(encoding='utf-8')
    def replace(old,new):
        nonlocal s
        require(s.count(old)==1,'R4 anchor: '+old[:60])
        s=s.replace(old,new)
    replace('struct server_slot {','#include "vision63r4.h"\n\nstruct server_slot {')
    replace('    mtmd::batch_ptr mbatch = nullptr;', '''    mutable q4r_vision63r4::state vision63;
    mtmd::batch_ptr mbatch = nullptr;''')
    replace('        mbatch.reset();','''        mbatch.reset();
        vision63.finish();''')
    replace('        q4r_dual.reset(); // both drafters must die before target','''        for (auto & slot : slots) {
            slot.mbatch.reset();
            slot.vision63.finish();
        }
        q4r_dual.reset(); // both drafters must die before target''')
    replace('            slot.mctx                   = mctx;', '''            slot.mctx                   = mctx;
            if (mctx && q4r_guard63_nano(model_tgt)) {
                slot.vision63.path=mmproj_path;
                slot.vision63.params=mparams;
            }''')
    replace('            mparams.media_marker     = get_media_marker();',r'''            mparams.media_marker     = get_media_marker();
            if (common_get_gguf_info(params_base.model.path).arch=="nemochonk") {
                if (!q4r_vision63r4::flag("Q4R_VISION_FA63R4",true))
                    mparams.flash_attn_type=LLAMA_FLASH_ATTN_TYPE_DISABLED;
                if (q4r_vision63r4::flag("Q4R_VISION_OPS63R4"))
                    mparams.cb_eval=q4r_vision63r4::probe;
                SRV_INF("Q4R_VISION63R4 stage=config gpu_requested=%d fa=%d probe=%d retry=%d compare=%d\n",
                        int(mparams.use_gpu),int(mparams.flash_attn_type),int(mparams.cb_eval!=nullptr),
                        int(q4r_vision63r4::flag("Q4R_VISION_RETRY63R4",true)),
                        int(q4r_vision63r4::flag("Q4R_VISION_AB63R4")));
            }''')
    replace('''    mbatch.reset(mtmd_batch_init(mctx));
    int32_t res = mtmd_batch_add_chunk(mbatch.get(), chunk.get());
    GGML_ASSERT(res == 0); // we should never have an empty batch''','''    const bool guard=!slot.vision63.path.empty() &&
            mtmd_input_chunk_get_type(chunk.get())==MTMD_INPUT_CHUNK_TYPE_IMAGE;
    std::vector<q4r_vision63r4::input> items;
    if (guard) items.push_back({chunk.get(),idx});
    auto * encoder=guard && slot.vision63.sticky ? slot.vision63.cpu.get() : mctx;
    if (!encoder) return -1;
    mbatch.reset(mtmd_batch_init(encoder));
    if (!mbatch) return -1;
    int32_t res = mtmd_batch_add_chunk(mbatch.get(), chunk.get());
    if (res!=0) { mbatch.reset(); return -1; }''')
    replace('''        n_added += (res == 0 ? 1 : 0);''','''        if (guard && !res) items.push_back({next_chunk->get(),size_t(next_idx)});
        n_added += (res == 0 ? 1 : 0);''')
    replace('''    if (res != 0) {
        SLT_ERR(slot, "failed to encode mtmd batch for chunk idx = %zu, res = %d\\n", idx, res);''',r'''    if (guard) {
        if (q4r_vision63r4::resolve(slot.vision63,llama_get_model(slot.ctx_tgt),mbatch,items,res)) return 0;
        mbatch.reset();
        SLT_ERR(slot, "Q4R_VISION63R4 stage=reject idx=%zu before_target=1\n",idx);
        return -1;
    }
    if (res != 0) {
        SLT_ERR(slot, "failed to encode mtmd batch for chunk idx = %zu, res = %d\n", idx, res);''')
    replace('''                            send_error(slot, "failed to process mtmd chunk", ERROR_TYPE_SERVER);''','''                            const bool invalid_image63=!slot.mbatch && !slot.vision63.path.empty() &&
                                mtmd_input_chunk_get_type(slot.task->tokens.find_chunk(cur_token_idx).get())==MTMD_INPUT_CHUNK_TYPE_IMAGE;
                            send_error(slot, invalid_image63 ? "Nano image projection failed before target decode" :
                                    "failed to process mtmd chunk", ERROR_TYPE_SERVER);''')
    replace('''                batch.truncate(n_tokens_prev);
                send_error(slot, "failed to process mtmd chunk", ERROR_TYPE_SERVER);
                slot.release();''','''                batch.truncate(n_tokens_prev);
                const bool bad63=!embd && !slot.vision63.path.empty() &&
                        mtmd_input_chunk_get_type(chunk.get())==MTMD_INPUT_CHUNK_TYPE_IMAGE;
                send_error(slot,bad63 ? "Nano image projection failed before target decode" :
                           "failed to process mtmd chunk", ERROR_TYPE_SERVER);
                if (q4r_guard63_nano(model_tgt)) discard63r3(slot);
                slot.release();''')
    path.write_text(s,encoding='utf-8')
    path=server/'server.cpp'
    s=path.read_text(encoding='utf-8')
    replace('if (auto63r3 && !pinned63r3 && embedded63r3 && !set','if (auto63r3 && !pinned63r3 && (embedded63r3 || split63r3) && !set')
    replace('Unknown/split targets stay on the pre-grouping route.', 'R4 restores grouped prefill for split Nano as well.')
    path.write_bytes(s.encode())

def apply(src,work):
    proof=prev.apply(src,work)
    expected=parent.stage.verify(src,work/'expected-r3.json')
    proof['base_r3']=dict(proof['server'])
    require(proof['base_r3']==json.loads((here.parent/'r3/host.json').read_bytes())['server'],'R3 source drift')
    install(src)
    for name in ('tools/server/server.cpp','tools/server/server-context.cpp','tools/server/vision63r4.h'):
        data=(src/name).read_bytes()
        record=dict(bytes=len(data),sha256=digest(data))
        require(expected.get(name)!=record,'R4 source unchanged')
        proof['server'][name]=expected[name]=record
    (work/'expected-r4.json').write_text(json.dumps(expected,indent=2))
    parent.stage.verify(src,work/'expected-r4.json')
    return proof
