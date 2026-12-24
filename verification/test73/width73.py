"""Install a supplemental pure-MTP comparison and observe the final choice."""
from pathlib import Path

here = Path(__file__).resolve().parent


def transform(s, fixture=False):
    def edit(a, b):
        nonlocal s
        if s.count(a) != 1:
            raise ValueError('width73 anchor drift ' + a[:72])
        s = s.replace(a, b)

    a = 'struct policy70 {\n    width72 widths;'
    edit(a, (here/'width73.inc').read_text(encoding='utf8')+'\n'+a+'\n    width73 pairs73;')
    a = '                            q4r63::flag("Q4R_MTP72");'
    edit(a, a+'''
                        policy72.pairs73.enabled=policy72.widths.enabled &&
                            q4r63::flag("Q4R_TEST73") && q4r63::flag("Q4R_MTP73");''')
    a = '                if (q4r63::flag("Q4R_TEST72") && q4r63::flag("Q4R_MTP72")) d.yield70.widths.report(int(task->id));'
    edit(a, a+'''
                if (q4r63::flag("Q4R_TEST72") && q4r63::flag("Q4R_MTP72") &&
                    q4r63::flag("Q4R_TEST73") && q4r63::flag("Q4R_MTP73"))
                    d.yield70.pairs73.report(int(task->id));''')
    a = '            slots.front().dict66.index.yield70.start=0;'
    edit(a, a+'\n            slots.front().dict66.index.yield70.pairs73.pending=0;')
    a = '            if (split_width63r6 && !q4r_nano60::fixed()) {'
    edit(a, '''            int offer73=0;
            bool pair73=false;
'''+a)
    a = '''                if (p72.enabled && p72.start && !slots.front().truncated && !slots.front().repeat61_tainted)
                    selected=p72.widths.select(p72.band,selected,d_max);'''
    edit(a, '''                if (p72.enabled && p72.start && !slots.front().truncated && !slots.front().repeat61_tainted) {
                    const int base73=selected;
                    selected=p72.widths.select(p72.band,selected,d_max);
                    if (p72.pairs73.enabled) {
                        if (selected==base73 && !slots.front().spec_is_replay) {
                            selected=p72.pairs73.choose(p72.widths,p72.band,base73,d_max,sa.n[1],sa.step,sa.at[1]);
                            pair73=selected!=base73;
                        }
                        if (selected!=base73) offer73=selected;
                    }
                }''')
    a = '            sa.d=selected; sa.d_ng=1; sa.left=7; sa.t_ng=1; sa.t_d=selected;'
    edit(a, a+'''
            if (offer73) {
                auto & p73=slots.front().dict66.index.yield70;
                p73.pairs73.resolve(pair73,offer73,sa.t_d,p73.widths.by[p73.band][offer73]);
            }''')
    a = '                    if (clk72.track72 && clk72.start && q4r_nano36_active && slots.size()==1)'
    edit(a, '''                    if (cost70.pairs73.pending)
                        cost70.pairs73.complete(cost70.widths,cost70.band,route68,int(n_draft));
'''+a)
    return s
