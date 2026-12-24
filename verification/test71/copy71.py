"""Install direct rejection feedback on the pinned Test70 dictionary."""
from pathlib import Path
here=Path(__file__).resolve().parent

def transform(s,fixture=False):
    def edit(a,b,n=1):
        nonlocal s
        if s.count(a)!=n: raise ValueError('copy71 anchor drift '+a[:68])
        s=s.replace(a,b)
    a='struct dictionary {\n    int match = 0;\n    policy70 yield70;'
    edit(a,(here/'copy71.inc').read_text(encoding='utf-8')+'\n'+a+'\n    feedback71 copy71;')
    edit('        yield70={};','        yield70={};\n        copy71=feedback71();')
    a='        if (!span) return; // collapse adjacent barriers'
    edit(a,'        copy71.barrier();\n'+a)
    a='        if (span < 32) ++span;\n        ++tokens;'
    edit(a,a+'''
        if(copy71.enabled && (copy71.need || copy71.live))
            copy71.committed(id,tokens,[&](int i){return back67(i);});''')
    a='        int width=yield70.resume('
    edit(a,'        copy71.begin();\n'+a)
    a='''        if (!width) return 0;
        ++hits;'''
    edit(a,'''        if (width && match>=8 && copy71.enabled && copy71.live) {
            for(int j=0;j<width;++j) {
                const int32_t replacement=copy71.correction(out[j],tokens,[&](int i){
                    return i<j ? out[j-1-i] : back67(i-j);
                });
                if(replacement<0) continue;
                ++copy71.matched;
                // The old continuation no longer owns this verification.
                yield70.clear();
                if(j) {
                    width=j;
                    ++copy71.trimmed;
                } else {
                    // Only choose an alternative that already occurs in the
                    // committed dictionary. Never append a guessed correction.
                    width=alternative71(out,limit,match,replacement);
                    if(width) ++copy71.rerouted;
                    else { ++copy71.skipped; copy71.blocked=true; }
                }
                break;
            }
        }
'''+a)
    # Keep query67 and mixed-chain proposals unchanged. The additional
    # search visits at most 32 entries in each of the 32-, 16- and 8-ID lists.
    a='    int list69(int *ids) const {'
    edit(a,'''    int alternative71(int32_t *out,int limit,int &length,int32_t replacement) {
        length=0;
        if(!out || limit<1 || limit>5 || span<8 || replacement<0 || heads.empty()) return 0;
        uint32_t keys[levels];
        const int count=make_keys(keys);
        const uint32_t first=end>capacity ? end-capacity : 0;
        int width=0;
        for(int level=count-1;level>=1;--level) {
            const int required=4<<level;
            uint32_t link=heads[keys[level]];
            for(int steps=0;steps<32 && link>first;++steps) {
                const uint32_t p=link-1;
                if(p-first<uint32_t(required)) break;
                link=at(p).prev[level];
                if(at(p).id!=replacement) continue;
                int n=0;
                while(n<span && uint32_t(n)<p-first && at(p-1-n).id==back67(n)) ++n;
                if(n<required) continue;
                int k=1;
                while(k<limit && uint32_t(k)<end-p && at(p+k).id>=0) {
                    if(copy71.correction(at(p+k).id,tokens,[&](int i){
                        return i<k ? at(p+k-1-i).id : back67(i-k);
                    })>=0) break;
                    ++k;
                }
                if(k>width || (k==width && n>length)) {
                    width=k;
                    length=n;
                    for(int i=0;i<k;++i) out[i]=at(p+i).id;
                    if(k==limit) return width;
                }
            }
        }
        return width;
    }

'''+a)
    a='if (!n && lk.cooldown==0 && !lk.shadow) n=index.fallback68'
    edit(a,'if (!n && !index.copy71.blocked && lk.cooldown==0 && !lk.shadow) n=index.fallback68')
    a='                if (q4r63::flag("Q4R_YIELD70")) d.yield70.report(int(task->id));'
    edit(a,a+'\n                if (q4r63::flag("Q4R_COPY71")) d.copy71.report(int(task->id));')
    a='                            !q4r63::flag("Q4R_MIX67_SHADOW");\n                        auto & m=slot.mix67;'
    edit(a,'''                            !q4r63::flag("Q4R_MIX67_SHADOW");
                        slot.dict66.index.copy71.enabled=slot.dict66.index.yield70.enabled &&
                            q4r63::flag("Q4R_COPY71") && q4r63::flag("Q4R_TEST71",true);
                        auto & m=slot.mix67;''')
    for count in (16,24):
        a='\n'+' '*count+'slot.dict66.index.yield70.clear();'
        edit(a,a+'\n'+' '*count+'slot.dict66.index.copy71.barrier();')
    a='                    slot.timings68.finish(route68,int(n_draft),int(accepted.size())-1,end70);'
    edit(a,a+'''
                    auto & copy71=slot.dict66.index.copy71;
                    if (copy71.enabled && route68==2 && !slot.truncated && !slot.repeat61_tainted &&
                            n_draft>0 && n_draft<=5 && slot.spec_sample.width32==int(n_draft) &&
                            slot.spec_draft.size()==n_draft && !accepted.empty() && accepted.size()<=n_draft &&
                            std::equal(accepted.begin(),accepted.end()-1,slot.spec_draft.begin()))
                        copy71.observe(slot.spec_draft.data(),int(n_draft),int(accepted.size())-1,int(accepted.back()));''')
    return s
