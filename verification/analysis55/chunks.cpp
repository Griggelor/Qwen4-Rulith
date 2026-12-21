/* Exercise the actual MTMD serialization, server_tokens and media gate together.
 * The upstream implementation defines the chunk constructors privately. */
#include "tools/mtmd/mtmd.cpp"
clip_logger_state g_logger_state = {[](ggml_log_level,const char * s,void *) { std::fputs(s,stderr); },nullptr};

mtmd::input_chunk_ptr make_chunk55(bool audio,const char * id) {
    mtmd_input_chunk pic{},sound{};
    pic.type=MTMD_INPUT_CHUNK_TYPE_IMAGE;
    pic.tokens_image=std::make_unique<mtmd_image_tokens>();
    auto & im=*pic.tokens_image;
    im.pos=MTMD_POS_TYPE_MROPE;
    im.id=id;
    im.nx=2; im.ny=3;
    im.batch_f32.entries.emplace_back().set_size({2,3},false,false);
    sound.type=MTMD_INPUT_CHUNK_TYPE_AUDIO;
    sound.tokens_audio=std::make_unique<mtmd_audio_tokens>();
    sound.tokens_audio->id="sound-a";
    sound.tokens_audio->n_tokens=4;
    sound.tokens_audio->batch_f32.entries.emplace_back().set_size({2,2},false,true);
    return mtmd::input_chunk_ptr(mtmd_input_chunk_copy(audio ? &sound : &pic));
}

bool placeholder55(const mtmd_input_chunk * c) { return c->is_placeholder(); }
