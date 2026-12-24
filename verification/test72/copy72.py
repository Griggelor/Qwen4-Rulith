"""Add weak-copy selection after Test71's ordinary dictionary lookup."""
from pathlib import Path

here = Path(__file__).resolve().parent


def transform(s, fixture=False):
    def edit(a, b, n=1):
        nonlocal s
        if s.count(a) != n:
            raise ValueError('copy72 anchor drift ' + a[:72])
        s = s.replace(a, b)

    a = 'struct dictionary {\n    int match = 0;\n    policy70 yield70;\n    feedback71 copy71;'
    edit(a, (here/'copy72.inc').read_text(encoding='utf-8')+'\n'+a+'\n    length72 copy72;')
    a = '        copy71=feedback71();'
    edit(a, a+'\n        copy72=length72();')
    a = '        copy71.barrier();'
    edit(a, a+'\n        copy72.barrier();')
    for count in (16,24):
        prefix = '\n'+' '*count+'slot.dict66.index.'
        edit(prefix+'copy71.barrier();', prefix+'copy71.barrier();'+prefix+'copy72.barrier();')
    a = '''        if(copy71.enabled && (copy71.need || copy71.live))
            copy71.committed(id,tokens,[&](int i){return back67(i);});'''
    edit(a, '''        if(copy71.enabled && (copy71.need || copy71.live)) {
            const auto prior72=copy71.learned;
            copy71.committed(id,tokens,[&](int i){return back67(i);});
            if(copy72.enabled && prior72!=copy71.learned)
                copy72.remember(copy71.rejected,tokens,[&](int i){return back67(i);});
        }''')
    a = '        if (width && match>=8 && copy71.enabled && copy71.live) {'
    edit(a, '''        if (width && match>=8 && copy72.enabled)
            copy72.audit(out,width,tokens,[&](int i){return back67(i);});
'''+a)
    a = '                            q4r63::flag("Q4R_COPY71") && q4r63::flag("Q4R_TEST71",true);'
    edit(a, a+'''
                        slot.dict66.index.copy72.enabled=slot.dict66.index.copy71.enabled &&
                            q4r63::flag("Q4R_TEST72") && q4r63::flag("Q4R_COPY72");''')
    a = '            slots.front().dict66.index.yield70.start=0;'
    edit(a, a+'\n            slots.front().dict66.index.copy72.cancel();')
    a = '                    direct=y70.direct(direct,slot.dict66.index.match,held70);'
    edit(a, '''                    const int base72=y70.direct(direct,slot.dict66.index.match,held70);
                    auto & copy72=slot.dict66.index.copy72;
                    direct=base72;
                    if (copy72.enabled && !slot.truncated && !slot.repeat61_tainted && !slot.spec_is_replay &&
                            !slot.dict66.index.pending68 && !slot.lookup32.shadow) {
                        direct=copy72.choose(5,slot.dict66.index.match,base72,y70.band,y70.start);
                        if(base72==2 && direct==5) --y70.trimmed;
                        if(base72==5 && direct<5) ++y70.trimmed;
                    }''')
    a = '                    const auto end70=ggml_time_us();'
    edit(a, a+'''
                    auto & pending72=slot.dict66.index.copy72;
                    if (pending72.pending) pending72.finish(route68,int(n_draft),int(accepted.size())-1,
                        cost70.start,end70,!slot.truncated && !slot.repeat61_tainted &&
                        !accepted.empty() && accepted.size()<=n_draft+1 &&
                        (route68!=1 || (slot.spec_sample.width32==int(n_draft) &&
                         slot.spec_draft.size()==n_draft &&
                         std::equal(accepted.begin(),accepted.end()-1,slot.spec_draft.begin()))));''')
    a = '                if (q4r63::flag("Q4R_COPY71")) d.copy71.report(int(task->id));'
    edit(a, a+'''
                if (q4r63::flag("Q4R_TEST72") && q4r63::flag("Q4R_COPY72")) d.copy72.report(int(task->id));''')
    return s
