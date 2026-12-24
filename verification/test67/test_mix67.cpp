#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>
#include "dict67.h"
#include "mix67.h"
#include "mix67_draft.h"

using llama_token=int32_t;
struct llama_token_data { int32_t id; float logit,p; };
struct llama_token_data_array { llama_token_data *data; size_t size; };
using distribution=std::vector<llama_token_data>;
using probabilities=std::vector<distribution>;
using tokens=std::vector<int32_t>;
using dictionary=q4r66::dictionary;
using state=q4r67::state;

struct fixture {
    dictionary d;
    state m;
    fixture() {
        m.enabled=true;
        m.requested=m.budget=3;
    }
    void add(int v) { d.push(v); m.committed(d,false); }
    static int invoke(void * opaque,const int32_t * p,int n,int32_t * out,int room) {
        auto & f=*static_cast<fixture *>(opaque);
        return f.m.propose(f.d,p,n,out,room);
    }
    bool run(tokens & r,probabilities & q,int w=3) {
        return q4r67_draft::append({this,invoke},r,q,w,[](int t){return t>0 && t<1000;});
    }
};

static void exercise() {
    for (int n:{1,2}) for (int width=n+1;width<=3;++width) {
        for (int accepted=0;accepted<=width;++accepted) {
            fixture f;
            for (int i=1;i<=13;++i) f.add(i);
            f.add(-1);
            for (int i=1;i<=10;++i) f.add(i);
            f.m.requested=f.m.budget=width;
            tokens r;
            probabilities q;
            for (int i=0;i<n;++i) {
                r.push_back(11+i);
                q.push_back({{11+i,.3f,.6f},{21+i,.1f,.4f}});
            }
            const auto prior=q;
            assert(f.run(r,q,width));
            assert(int(r.size())==width && r.size()==q.size());
            for (int i=0;i<width;++i) {
                assert(r[i]==11+i);
                if (i<n) {
                    assert(q[i].size()==prior[i].size());
                    for (int j=0;j<2;++j) {
                        assert(q[i][j].id==prior[i][j].id && q[i][j].p==prior[i][j].p);
                    }
                } else assert(q[i].empty());
            }
            f.m.finish(width,accepted,2100);
            assert(f.m.rounds==1 && f.m.reached==unsigned(accepted>=n));
            assert(f.m.prefix_kept==unsigned(std::min(n,accepted)));
            assert(f.m.tail_kept==unsigned(std::max(0,accepted-n)));
            assert(f.d.tokens==23 && f.d.back67(0)==10 && f.d.probes==0 && !f.d.hits);
            f.m.clear_round();
            assert(!f.m.prefix && !f.m.budget && !f.m.started && !f.m.tail);
        }
    }
}

static void guards() {
    fixture f;
    for (int i=1;i<=13;++i) f.add(i);
    f.add(-1);
    for (int i=1;i<=10;++i) f.add(i);
    tokens r{11}; probabilities q{{{11,.5f,1.f}}};
    f.m.shadow=true;
    assert(!f.run(r,q) && f.m.matches[0]==1 && !f.m.prefix);
    f.m.shadow=false; f.m.after=2;
    assert(!f.run(r,q)); f.m.after=0;
    f.m.budget=2; assert(!f.run(r,q)); f.m.budget=3;
    assert(!f.run(r,q,4) && !f.run(r,q,1));
    r[0]=22; q[0][0].id=22;
    assert(!f.run(r,q));
    r[0]=0; q[0][0].id=0;
    assert(!f.run(r,q));
    r[0]=11; q[0][0].id=12;
    assert(!f.run(r,q));
    q[0][0].id=11; q[0][0].p=0;
    assert(!f.run(r,q));
    q[0].clear(); assert(!f.run(r,q));
    q.clear(); assert(!f.run(r,q));
    q={{{11,1.f,1.f}}};
    f.add(-1); f.add(10);
    assert(!f.run(r,q) && r.size()==1 && q.size()==1);
    f.m.invalidate(); assert(!f.run(r,q) && !f.m.enabled);
    fixture g;
    for (int i:{1,2,3,4,5,-1,6,7,8,-1,1,2,3}) g.add(i);
    r={4}; q={{{4,0,1}}};
    assert(g.run(r,q) && r.size()==2 && r.back()==5 && q.back().empty());
    fixture fresh;
    for (int i:{1,2,3}) fresh.add(i);
    r={4};q.resize(1);
    assert(!fresh.run(r,q));
}

// Raw exhaustive continuation scan. Prefix rows can only be in the query.
static tokens oracle(const tokens & h,const tokens & p,int room,int & best) {
    tokens q=h;
    q.insert(q.end(),p.begin(),p.end());
    tokens answer;
    best=0;
    for (size_t j=4;j<h.size();++j) {
        if (h[j]<0) continue;
        int n=0;
        while (size_t(n)<j && n<32 && h[j-n-1]>=0 && h[j-n-1]==q[q.size()-n-1]) ++n;
        if (n<4 || n<best) continue;
        tokens candidate;
        for (size_t k=j;k<h.size() && h[k]>=0 && int(candidate.size())<room;++k) candidate.push_back(h[k]);
        if (n>best || candidate.size()>=answer.size()) { best=n; answer=candidate; }
    }
    return answer;
}

static void compare() {
    dictionary d;
    std::mt19937 rng(67);
    for (int task=0;task<100;++task) {
        d.reset();
        tokens h;
        for (int step=0;step<80;++step) {
            const int t=(rng()%23==0) ? -1 : int(rng()%13)+1;
            d.push(t); h.push_back(t);
            for (int depth=0;depth<=2;++depth) {
                tokens p;
                for (int i=0;i<depth;++i) p.push_back(int(rng()%13)+1);
                const int room=depth==0 ? 5 : 3-depth;
                int32_t out[5]={};
                int match=0,expected=0;
                uint64_t collisions=0;
                auto want=oracle(h,p,room,expected);
                int n=d.query67(p.data(),depth,out,room,match,collisions);
                assert(n==int(want.size()) && match==expected && tokens(out,out+n)==want);
                if (!depth) {
                    assert(d.predict(out,room)==n && d.match==match && tokens(out,out+n)==want);
                }
            }
        }
        // Force long, short and full prefix hits in addition to random queries.
        for (int depth:{1,2}) for (int len=4;len<=32;++len) {
            d.reset();
            for (int t=1;t<=len+2;++t) d.push(t);
            d.cut();
            for (int t=1;t<=len-depth;++t) d.push(t);
            int32_t p[2]={len-depth+1,len},out[2]={};
            int match=0;
            uint64_t collisions=0;
            assert(d.query67(p,depth,out,3-depth,match,collisions)==3-depth);
            assert(match==len && out[0]==len+1 && (depth!=1 || out[1]==len+2));
        }
    }
    for (int i=0;i<1050000;++i) d.push(1000+i);
    d.cut();
    for (int i=1;i<=8;++i) d.push(i);
    int32_t p[1]={9},out[2]={};
    int match=0;
    uint64_t collisions=0;
    assert(!d.query67(p,1,out,2,match,collisions));
    assert(!d.query67(p,3,out,2,match,collisions));
    std::puts("PASS67 24000 exhaustive continuation comparisons, 5800 forced hits, ring and controls");
}

static void recycle() {
    fixture f;
    f.m.recycle=true;
    for (int t:{11,11,11,12}) {
        f.add(-1);
        for (int i=3;i<=10;++i) f.add(i);
        f.add(t);
    }
    f.add(-1);for (int i=3;i<10;++i) f.add(i);
    tokens r{10}; probabilities q{{{10,0,1}}};
    assert(f.run(r,q) && r.back()==11 && f.m.source==2 && f.m.match==8);
    f.m.finish(2,2,900);
    assert(f.m.recycled==1);
    fixture a;
    for (int i=3;i<10;++i) a.add(i);
    int32_t p[1]={10};
    for (int i=0;i<2;++i) a.m.candidates.add(a.d,p,1,44,false);
    int kind=0;
    assert(a.m.candidates.get(a.d,p,1,false,kind)<0);
    assert(a.m.candidates.get(a.d,p,1,true,kind)==44 && kind==3);
    a.m.candidates.boundary();
    assert(a.m.candidates.get(a.d,p,1,true,kind)<0);
    // Exact keys checked even when two suffixes hash to the same bucket.
    std::array<int,4096> seen{};
    int s1=0,s2=0;
    for (int i=1;i<5000;++i) {
        q4r67::bank::key_type key;
        p[0]=i;
        const int bucket=q4r67::bank::key(a.d,p,1,0,key);
        assert(bucket>=0);
        if (seen[bucket]) { s1=seen[bucket]; s2=i; break; }
        seen[bucket]=i;
    }
    assert(s1 && s2);
    for (int i=0;i<2;++i) a.m.candidates.add(a.d,&s1,1,42,false);
    assert(a.m.candidates.get(a.d,&s2,1,true,kind)<0);
    a.m.candidates.add(a.d,&s2,1,64,false);
    assert(a.m.candidates.collisions>0 && a.m.candidates.get(a.d,&s1,1,true,kind)<0);
    q4r67::patterns cycles;
    dictionary d;
    for (int i=0;i<10;++i) { d.push(1+i%2); cycles.observe(d,true); }
    assert(cycles.cycles>0 && cycles.hits==cycles.trials && cycles.trials>0);
    d.cut(); cycles.observe(d,false);
    assert(cycles.expected<0);
    for (int i=0;i<6;++i) { d.push(1); cycles.observe(d,true); }
    assert(cycles.repeats>0);
}

static void cost() {
    q4r67::cost c;
    assert(c.choose(0,3,1,2)==2);
    for (int i=0;i<6;++i) {
        c.reference[0][3].add(1,1000);
        c.direct[0][0][2].add(0,1250);
        c.mixed[0][1][2].add(1,1400);
    }
    assert(c.choose(0,3,1,2)==0);
    assert(c.choose(1,3,1,2)==2);
    assert(!c.use_direct(0,0,2,3));
    assert(c.use_direct(0,1,2,3) && c.use_direct(0,0,2,2));
    for (int i=0;i<4;++i) c.mixed[0][1][1].add(1,500);
    assert(c.choose(0,3,1,2)==1);
    assert(c.shortened==1 && c.declines==1 && c.direct_declines==1);
    assert(c.band(16383)==0 && c.band(16384)==1 && c.band(65536)==2 && c.band(131072)==3);
    c.reference[0][1].add(1,0); assert(!c.reference[0][1].samples);
}
#ifdef PINNED_SELECTOR
#include "selector67.inc"
static void selector() {
    std::vector<double> w;
    uint32_t examples[4]{};
    for (int depth:{1,2}) for (unsigned seed=0;seed<8192;++seed) {
        std::mt19937 sampler(seed),reference(seed),draft(seed+101);
        int accepted=0;
        for (int i=0;i<=3;++i) {
            distribution q;
            std::vector<double> probs={.6,.4};
            int x=-1;
            if (i<depth) {
                q={{11,0,.60f},{21,0,.40f}};
                x=q[spec_draw(probs,draft)].id;
            } else if (i<3) x=11;
            llama_token_data row[]={{11,0,.37f},{21,0,.43f},{22,0,.20f}};
            const llama_token_data_array p={row,3};
            bool a=false,b=false;
            const size_t selected=spec_select(p,i<3 ? &q : nullptr,x,sampler,w,&a);
            const size_t control=spec_select(p,i<depth ? &q : nullptr,x,reference,w,&b);
            assert(selected==control && sampler==reference);
            assert(a==(i<depth ? b : i==3 || row[selected].id!=x));
            if (a) break;
            ++accepted;
        }
        assert(accepted>=0 && accepted<=3);
        ++examples[accepted];
    }
    for (int n:examples) assert(n>0);
    std::printf("PASS67 pinned sampler, 16384 mixed RNG streams, kept 0/1/2/3: %u %u %u %u\n",examples[0],examples[1],examples[2],examples[3]);
}
#endif
int main() {
    exercise();guards();compare();recycle();cost();
#ifdef PINNED_SELECTOR
    selector();
#endif
    std::puts("PASS67 mixed prefixes, deterministic tails, q preservation, rejects, isolation and cost");
}
