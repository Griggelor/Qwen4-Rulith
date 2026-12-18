"""Apply Test32 only to the exact Test30 sources replayed in run 50311330463."""
import hashlib
from pathlib import Path
import sys

root=Path(sys.argv[1])
here=Path(__file__).parent
files={}
for name,expected in {
    "tools/server/server-context.cpp":"5bddcbc2897099e9d0c00cc203296b3ca7cfc460146d83ee08a1cb40dbae95ec",
    "common/speculative.cpp":"d1e8a680e50465650da57cf74a091b7ed79425d939a1ccfb2b4aa5db4bc6ecae",
    "common/speculative.h":"5d0fd2c9d9709c32c81122976ab7ca026982203e12bc9247762f77ea66c88a87",
}.items():
    raw=(root/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError("unexpected source "+name)
    files[name]=raw.decode()

def change(a,b):
    if files[path].count(a)!=1:raise ValueError("unexpected anchor "+a[:80])
    files[path]=files[path].replace(a,b)

path="common/speculative.h"
needle="    float q4r_scale30[3]={1.f,1.f,1.f};"
change(needle,needle+"\n    llama_token lookup32[3]{};\n    int width32=0;")
path="common/speculative.cpp"
needle="        batch.clear();\n\n        // keep track of which sequences are still drafting"
start=files[path].index("struct common_speculative_impl_draft_mtp")
pos=files[path].index(needle,start)
# Return inside the MTP implementation. The outer dispatcher records impl_last
# as usual. process() still catches up both contexts on the target verify rows.
files[path]=files[path][:pos]+r"""        if (n_seq==1 && dparams.size()==1 && dparams[0].drafting && dparams[0].sample &&
                dparams[0].sample->width32>0) {
            auto & dp=dparams[0];
            const auto & sp=*dp.sample;
            GGML_ASSERT(sp.width32<=3 && sp.width32==dp.n_max && sp.q && !dp.result_q);
            dp.result->assign(sp.lookup32,sp.lookup32+sp.width32);
            // One empty distribution per position selects spec_select's native
            // target draw + match rule. No proposal RNG or temperature fit.
            sp.q->clear();
            sp.q->resize(sp.width32);
            return;
        }

"""+files[path][pos:]
path="tools/server/server-context.cpp"
needle="struct server_slot {"
change(needle,(here/"lookup.inc").read_text()+"\n"+needle)
needle="    bool enabled30=false, live30=false;"
change(needle,needle+"\n    bool fit_allowed32=false;\n    q4r_lookup32 lookup32;")
needle="                slot.enabled30=slot.live30=false;"
change(needle,needle+"""
                slot.lookup32=q4r_lookup32{};
                slot.spec_sample.width32=0;
                slot.fit_allowed32=false;""")
change("!std::getenv(\"STRIX_SPEC_QSCALE\") && q4r_can_fit30(slot.smpl.get()) &&",
       "!std::getenv(\"STRIX_SPEC_QSCALE\") &&")
needle=r'                    if (q4r_auto_active26) SLT_INF(slot,"Q4R_RATE30 enabled=%d\n",int(slot.enabled30));'
change(needle,r"""                    // Native sampling already excludes backend sampling. A grammar
                    // still blocks fitting. It need not block timing verified yields.
                    const bool fit_ok=q4r_can_fit30(slot.smpl.get());
                    const int mode=q4r_env_state("Q4R_LOOKUP32");
                    const bool shadow=q4r_env_state("Q4R_SHADOW32")==1;
                    const bool test32=q4r_env_state("Q4R_TEST32")==-1 || q4r_env_state("Q4R_TEST32")==1;
                    slot.enabled30=slot.enabled30 && (test32 || fit_ok);
                    slot.fit_allowed32=slot.enabled30 && fit_ok;
                    slot.lookup32.enabled=test32 && slot.enabled30 && (mode==-1 || mode==1);
                    slot.lookup32.shadow=shadow;
                    if (q4r_auto_active26) {
                        SLT_INF(slot,"Q4R_RATE30 enabled=%d\n",int(slot.enabled30));
                        SLT_INF(slot,"Q4R_GATE32 rate=%d fit=%d lookup=%d shadow=%d sampler_fit=%d fixed=%d pure=%d proposal=%d qscale_override=%d adapt30=%d mode=%d test32=%d\n",
                            int(slot.enabled30),int(slot.fit_allowed32),int(slot.lookup32.enabled),int(shadow),
                            int(fit_ok),int(sp.seed!=LLAMA_DEFAULT_SEED),int(common_speculative_q4r_pure_mtp(spec.get())),
                            int(q4r_proposal29),int(std::getenv("STRIX_SPEC_QSCALE")!=nullptr),q4r_env_state("Q4R_ADAPT30"),mode,int(test32));
                    }""")
needle="        bool q4r_single = false;"
change(needle,needle+"""
        if (slots.size()==1) slots.front().lookup32.width=0;""")
needle='                SLT_WRN(slot, "slot context shift,'
change(needle,"                slot.lookup32.invalidate();\n"+needle)
needle="                        q4r_single = true;"
change(needle,needle+r"""
                        auto & lk=slot.lookup32;
                        if(lk.enabled && slot.spec_sampling && d_max<=3 && !slot.spec_is_replay) {
                            const int64_t start32=ggml_time_us();
                            int available=lk.find(slot.prompt.tokens,slot.sampled,d_max);
                            for(int i=0;i<available;++i) {
                                if(lk.candidate[i]>=llama_vocab_n_tokens(vocab) || llama_vocab_is_eog(vocab,lk.candidate[i]))
                                    available=i;
                            }
                            auto & sa=spec_adapt;
                            double baseline=0;
                            for(int d=1;d<=d_max;++d)
                                if(sa.n[1][d]>=4 && sa.ms[1][d]>0)
                                    baseline=std::max(baseline,sa.tok[1][d]/sa.ms[1][d]);
                            const int width=lk.choose(available,baseline,sa.single_band);
                            lk.search_us+=ggml_time_us()-start32;
                            if(width) {
                                n_draft_cap=n_draft_cap_sampled=width;
                                sa.t_d=-1; // never train the MTP estimator on a copy
                                if(lk.verified<4 || lk.verified%64==0)
                                    SRV_INF("Q4R_LOOKUP32 class=%d width=%d mtp_tps=%.2f\n",lk.cls,width,1000*baseline);
                            }
                        }""")
needle="                            slot.live30=slot.enabled30 && q4r_single && !slot.spec_is_replay &&"
change(needle,"""                            auto & lk=slot.lookup32;
                            if(lk.width!=n_draft_max || !q4r_single || slot.spec_is_replay) lk.width=0;
                            slot.spec_sample.width32=lk.width;
                            for(int i=0;i<lk.width;++i) slot.spec_sample.lookup32[i]=lk.candidate[i];
                            slot.live30=slot.fit_allowed32 && !lk.width && q4r_single && !slot.spec_is_replay &&""")
needle="                        slot.spec_is_replay = true;"
change(needle,"""                        if(slot.lookup32.width) {
                            ++slot.lookup32.repairs;
                            slot.lookup32.width=0;
                        }
"""+needle)
needle="                common_speculative_accept(spec.get(), slot.id, accepted.size() - 1);"
change(needle,needle+"""
                if (slot.lookup32.width && !slot.spec_is_replay)
                    slot.lookup32.commit(int(accepted.size())-1,ggml_time_us()-spec_adapt.t0);""")
needle="            spec_adapt_done();"
change(needle,"""            if(slots.size()==1 && slots.front().lookup32.width) {
                auto & lk=slots.front().lookup32;
                const auto & sa=spec_adapt;
                const int64_t sent=spec_adapt_tokens_so_far()-sa.t_gen0;
                if(sa.t_pure && sa.t_gen_rows==lk.width+1 && sent>=1 && sent<=lk.width+1 &&
                        !slots.front().spec_is_replay)
                    lk.by_match[lk.cls][lk.width].add(lk.width,int(sent),(ggml_time_us()-sa.t0)/1e3);
            }
"""+needle)
needle='            SLT_INF(*this,"Q4R_REQUEST schema=1'
change(needle,r"""            const auto & lk=lookup32;
            if(lk.enabled) {
                SLT_INF(*this,"Q4R_RESULT32 searches=%d matches=%d offers=%d verified=%d drafted=%d accepted=%d restores=%d classes=%d,%d widths=%d,%d,%d reached=%d,%d,%d hit=%d,%d,%d search_us=%lld through_accept_us=%lld\n",
                    lk.searches,lk.matches,lk.offers,lk.verified,lk.proposed,lk.kept,lk.repairs,
                    lk.by_class[0],lk.by_class[1],lk.by_depth[1],lk.by_depth[2],lk.by_depth[3],
                    lk.reach[0],lk.reach[1],lk.reach[2],lk.hit[0],lk.hit[1],lk.hit[2],
                    (long long)lk.search_us,(long long)lk.verify_us);
            }
"""+needle)
for p,s in files.items():
    (root/p).write_bytes(s.encode())
    print("Test32 staged",p,hashlib.sha256(s.encode()).hexdigest())
