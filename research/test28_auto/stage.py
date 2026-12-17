"""Apply a bounded server-only delta to the verified Test26 replay."""
from pathlib import Path
import hashlib,sys
HERE=Path(__file__).resolve().parent
def patch(root):
    path=root/"tools/server/server-context.cpp"
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!="fdde91d238f278ed2c422322392cd1390e2a48b0e7a2f54c9e3ddbdf94c8f3c2":
        raise ValueError("unexpected Test26 server source")
    s=raw.decode()
    def change(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError(a[:100])
        s=s.replace(a,b)
    # The original policy's closed admission remains the clone guard.
    change("namespace q4r_auto26 {",(HERE/"policy.inc").read_text().rstrip()+"\nnamespace q4r_auto26 {")
    change("        int     single_task = -1;","        int     held28 = 0;\n        int     single_task = -1;")
    change("        sa.single_task = slot.task->id;", "        sa.held28 = 0;\n        sa.single_task = slot.task->id;")
    change("        q4r_auto_active26=safe26 && spec_adapt_on();",r'''        const bool pure28=common_speculative_q4r_pure_mtp(spec.get());
        const auto & draft28=params_base.speculative.draft;
        const char * blocked28=q4r_auto28::gate(target_ok||flash26,pure28,
                ctx_dft && params_base.n_gpu_layers!=0,params_base.n_parallel,draft28.n_min,max26,
                params_base.speculative.has_synth(),bool(q4r_dual),
                requested26 && q4r_feature_on(true,master,q4r_env_state("Q4R_SINGLE_ADAPT")) && spec_adapt_on());
        q4r_auto_active26=!blocked28;
        if(requested26) {
            SRV_INF("Q4R_AUTO28 schema=1 eligible=%d reason=%s flash=%d pure=%d probabilistic=%d slots=%d min=%d max=%d\n",
                    int(q4r_auto_active26),blocked28 ? blocked28 : "ready",int(flash26),int(pure28),
                    int(draft28.probabilistic),int(params_base.n_parallel),int(draft28.n_min),max26);
        }''')
    change("        if (ms < 2000.0 && (n < 4 || ms < 3.0 * m)) {",'''        if (q4r_auto_active26 && sa.t_ng==1 && (ms<=0 || tok>sa.t_d+1)) return;
        if (ms < 2000.0 && (n < 4 || ms < 3.0 * m)) {''')
    change("        const int d_go = probe >= 0 ? probe : d_new;",r'''        if (auto26 && probe<0) {
            d_new=q4r_auto28::winner(tp,d_max,sa.held28);
            if (sa.held28!=d_new) {
                SRV_INF("Q4R_AUTO28_CHOICE schema=1 cap=%d max=%d tps1=%.2f tps2=%.2f tps3=%.2f\n",
                        d_new,d_max,1000*tp[1],1000*tp[2],d_max==3 ? 1000*tp[3] : 0.0);
            }
            sa.held28=d_new;
        }
        const int d_go = probe >= 0 ? probe : d_new;''')
    # A sampled fixed seed and samplers without native proposal tracking stay
    # on the old path. Never silently force greedy or change the user's cap.
    change("                if (slot.spec_sampling) {\n                    const uint32_t seed",r'''                if (q4r_auto_active26) {
                    const auto & cfg=task.params.sampling;
                    const bool fixed=cfg.seed!=LLAMA_DEFAULT_SEED;
                    const bool ok=q4r_auto28::request(params_base.speculative.draft.probabilistic,
                                                      slot.spec_sampling,cfg.temp,fixed);
                    SLT_INF(slot,"Q4R_AUTO28_REQUEST schema=1 allowed=%d native=%d fixed=%d reason=%s\n",
                            int(ok),int(slot.spec_sampling),int(fixed),ok ? "ready" : fixed ? "seed" : "sampler");
                }
                if (slot.spec_sampling) {
                    const uint32_t seed''')
    key="                        table_cap > 0 && slot.spec_draft.empty() && !slot.spec_is_replay &&"
    change(key,key+'''
                        (!q4r_auto_active26 || q4r_auto28::request(params_base.speculative.draft.probabilistic,
                                slot.spec_sampling,slot.task->params.sampling.temp,
                                slot.task->params.sampling.seed!=LLAMA_DEFAULT_SEED)) &&''')
    path.write_bytes(s.encode())
    print("Test28 server SHA256",hashlib.sha256(path.read_bytes()).hexdigest())
if __name__=="__main__":patch(Path(sys.argv[1]))
