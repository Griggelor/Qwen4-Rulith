// Scope to the instrumented R5 Pixtral FFN output, not ordinary language graphs.
static bool q4r_down63r6(const ggml_tensor * t) {
    if (t->op != GGML_OP_MUL_MAT || !(t->flags & GGML_TENSOR_FLAG_OUTPUT) ||
            strcmp(t->name,"ffn_out-29") || t->type != GGML_TYPE_F32 ||
            ggml_get_op_params_i32(t,0) != GGML_PREC_F32) return false;
    const auto * a = t->src[0];
    const auto * b = t->src[1];
    if (!a || !b || !(b->flags & GGML_TENSOR_FLAG_OUTPUT) ||
            a->type != GGML_TYPE_F32 || b->type != GGML_TYPE_F32 ||
            a->ne[0] != 6144 || b->ne[0] != 6144 || a->ne[1] != 2048 ||
            t->ne[0] != 2048 || t->ne[1] != b->ne[1] || b->ne[1] < 2 ||
            !ggml_is_matrix(a) || !ggml_is_matrix(b) || !ggml_is_matrix(t) ||
            !ggml_is_contiguous(a) || !ggml_is_contiguous(b) || !ggml_is_contiguous(t)) return false;
    const char * on = getenv("Q4R_PIXTRAL_F32_R6");
    return !on || !strcmp(on,"1");
}
