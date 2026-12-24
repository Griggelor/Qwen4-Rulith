"""Install Test72 on the pinned Test71 server with no common-library changes."""
from pathlib import Path
import hashlib,json
import copy72
here=Path(__file__).resolve().parent
pins=json.loads((here.parent/'test71/server.json').read_bytes())['server']

def transform(s,fixture=False):
    s=copy72.transform(s,fixture)
    def edit(a,b):
        nonlocal s
        if s.count(a)!=1: raise ValueError('host72 anchor drift '+a[:68])
        s=s.replace(a,b)
    a='struct policy70 {'
    edit(a,(here/'width72.inc').read_text(encoding='utf8')+'\n'+a+'\n    width72 widths;')
    a='                        auto & m=slot.mix67;\n                        const char * after67='
    edit(a,'''                        auto & policy72=slot.dict66.index.yield70;
                        policy72.widths.enabled=policy72.enabled && trial71 && q4r63::flag("Q4R_TEST72") &&
                            q4r63::flag("Q4R_MTP72");
                        slot.timings68.track72=slot.timings68.track71 && q4r63::flag("Q4R_TEST72") &&
                            q4r63::flag("Q4R_TRACK72") && q4r63::trace();
'''+a)
    edit('    bool track71=false;\n    int64_t call71','    bool track71=false,track72=false;\n    int64_t call71')
    a='                if (q4r63::flag("Q4R_YIELD70")) d.yield70.report(int(task->id));'
    edit(a,a+'\n                if (q4r63::flag("Q4R_TEST72") && q4r63::flag("Q4R_MTP72")) d.yield70.widths.report(int(task->id));')
    a='''            if (split_width63r6 && !q4r_nano60::fixed())
                selected=slots.front().dict66.index.yield70.choose(selected,d_max);'''
    edit(a,'''            if (split_width63r6 && !q4r_nano60::fixed()) {
                auto & p72=slots.front().dict66.index.yield70;
                selected=p72.choose(selected,d_max);
                if (p72.enabled && p72.start && !slots.front().truncated && !slots.front().repeat61_tainted)
                    selected=p72.widths.select(p72.band,selected,d_max);
            }''')
    a='                    if (cost70.start) cost70.finish(route68,int(n_draft),int(accepted.size())-1,'
    edit(a,r'''                    const auto &clk72=slot.timings68;
                    const bool map72=clk72.rows71==int(n_draft)+1 && clk72.start>0 &&
                        clk72.start<=clk72.call71 && clk72.call71<=clk72.done71 && clk72.done71<=end70;
                    if (cost70.start && cost70.widths.enabled)
                        cost70.widths.observe(cost70.band,route68,int(n_draft),int(accepted.size())-1,
                            cost70.start,end70,!slot.truncated && !slot.repeat61_tainted &&
                            slot.spec_draft.size()==n_draft && !accepted.empty() && accepted.size()<=n_draft+1 &&
                            std::equal(accepted.begin(),accepted.end()-1,slot.spec_draft.begin()));
                    if (clk72.track72 && clk72.start && q4r_nano36_active && slots.size()==1)
                        std::fprintf(stderr,"Q4R_STEP72 req=%d round=%llu route=%d width=%d keep=%d match=%d depth=%lld mapped=%d us=%lld target_us=%lld\n",
                            int(slot.task->id),slot.round63+1,route68,int(n_draft),int(accepted.size())-1,
                            route68==3 ? slot.mix67.match : route68 ? slot.dict66.index.match : 0,
                            (long long)slot.prompt.n_tokens()-int(n_draft),int(map72),
                            (long long)(end70-clk72.start),map72 ? (long long)(clk72.done71-clk72.call71) : -1LL);
'''+a)
    return s

def parsed(s,fixture=False):
    a='    if (!q4r_perf_configure(params)) {'
    if s.count(a)!=1:raise ValueError('server entry')
    return s.replace(a,r'''    // Observe the actual parsed value. Do not modify CLI precedence or file access.
    if (q4r_perf_env_state(std::getenv("Q4R_TEST72"))==1 &&
        q4r_perf_env_state(std::getenv("Q4R_TRACK72"))==1) {
        int count72=0;
        for(int i=1;i<argc;++i) {
            const std::string item(argv[i]);
            count72+=item=="--load-mode" || item=="-lm" || item.rfind("--load-mode=",0)==0 || item.rfind("-lm=",0)==0;
        }
        const auto m=params.load_mode;
        std::fprintf(stderr,"Q4R_LOAD72 options=%d mode=%s env=%d\n",count72,
             m==LLAMA_LOAD_MODE_NONE ? "none" : m==LLAMA_LOAD_MODE_AUTO ? "auto" :
             m==LLAMA_LOAD_MODE_MMAP ? "mmap" : m==LLAMA_LOAD_MODE_MLOCK ? "mlock" :
             m==LLAMA_LOAD_MODE_MMAP_MLOCK ? "mmap+mlock" : m==LLAMA_LOAD_MODE_DIRECT_IO ? "dio" : "unknown",
             int(std::getenv("LLAMA_ARG_LOAD_MODE")!=nullptr));
    }
'''+a)

def record(b):
    return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())

def install(src,fixture=False):
    todo={}
    for k,fn in [('tools/server/server-context.cpp',transform),('tools/server/server.cpp',parsed)]:
        data=(src/k).read_bytes()
        if not fixture and pins[k]!=record(data):raise ValueError('Test71 source drift '+k)
        out=fn(data.decode().replace('\r\n','\n'),fixture)
        todo[k]=(out.replace('\n','\r\n') if b'\r\n' in data else out).encode()
    for k,b in todo.items():(src/k).write_bytes(b)
    return {k:record(b) for k,b in todo.items()}
