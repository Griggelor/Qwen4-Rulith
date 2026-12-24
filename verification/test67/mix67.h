#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <vector>

// Request-owned state. A hypothetical suffix is a read-only view over the
// confirmed Test66 stream. No scores, RNG, KV pointers or model data are cached.
namespace q4r67 {
using token = int32_t;
using index = q4r66::dictionary;

struct bank {
    using key_type=std::array<token,8>;
    struct option { token id=-1; uint16_t confirmed=0, rejected=0; };
    struct entry {
        key_type key{};
        option choices[4]{};
        uint32_t generation=0;
    };
    std::vector<entry> table;
    uint32_t generation=1;
    unsigned long long confirmations=0, rejects=0, collisions=0, evictions=0;

    static int key(const index & h, const token * prefix, int count, int skip, key_type & k) {
        if (count<0 || count>2 || (count && !prefix)) return -1;
        uint32_t hash=2166136261U;
        for (int i=0;i<8;++i) {
            k[i]=i<count ? prefix[count-i-1] : h.back67(i-count+skip);
            if (k[i]<0) return -1;
            hash=(hash^uint32_t(k[i]))*16777619U;
        }
        return int((hash^(hash>>16))&4095U);
    }

    // Reject-only information expires at a boundary. Confirmed continuations
    // remain usable after the next segment has built its own exact suffix.
    void boundary() {
        if (++generation==0) { table.clear(); generation=1; }
    }

    void add(const index & h, const token * prefix, int count, token t, bool confirmed) {
        if (t<0) return;
        key_type k;
        const int bucket=key(h,prefix,count,confirmed ? 1 : 0,k);
        if (bucket<0) return;
        if (table.empty()) table.resize(4096);
        auto & e=table[bucket];
        if (e.key!=k) {
            if (e.generation) ++collisions;
            e=entry{};
            e.key=k;
        }
        if (e.generation!=generation) {
            for (auto & c:e.choices) c.rejected=0;
            e.generation=generation;
        }
        option * found=nullptr;
        option * weakest=&e.choices[0];
        for (auto & c:e.choices) {
            if (c.id==t) { found=&c; break; }
            if (c.confirmed<weakest->confirmed ||
                (c.confirmed==weakest->confirmed && c.rejected<weakest->rejected)) weakest=&c;
        }
        if (!found) {
            if (!confirmed && weakest->confirmed) return;
            if (weakest->id>=0) ++evictions;
            found=weakest;
            *found=option{t,0,0};
        }
        auto & n=confirmed ? found->confirmed : found->rejected;
        if (n<UINT16_MAX) ++n;
        if (confirmed) ++confirmations; else ++rejects;
    }

    // A confirmed consensus may override an ambiguous *short* suffix.
    // Rejected alternatives are opt-in. They may break a tie only if
    // the same token also occurred as a confirmed continuation, or if
    // there is no confirmed continuation for this key at all.
    token get(const index & h, const token * prefix, int count, bool allow_reject, int & source) const {
        source=0;
        if (table.empty()) return -1;
        key_type k;
        const int bucket=key(h,prefix,count,0,k);
        if (bucket<0 || table[bucket].key!=k) return -1;
        const auto & e=table[bucket];
        int strongest=0;
        for (int pass=0;pass<2;++pass) {
            if (pass && (!allow_reject || e.generation!=generation)) break;
            int best=0,second=0;
            token id=-1;
            for (const auto & c:e.choices) {
                if (pass && c.confirmed<strongest) continue;
                const int n=pass ? c.rejected : c.confirmed;
                if (n>best) { second=best; best=n; id=c.id; }
                else if (n>second) second=n;
            }
            if (best>=2 && best>2*second) { source=pass ? 3 : 2; return id; }
            strongest=best;
        }
        return -1;
    }
};

// Compare only real local measurements for matching input bands. Time starts
// just before draft and stops at verifier acceptance. Yield includes one
// following target draw per round, even if the MTP prefix failed immediately.
struct cost {
    struct cell {
        uint32_t samples=0;
        double us=0,yield=0;
        void add(int accepted,int64_t elapsed) {
            if (elapsed<1 || elapsed>2000000) return;
            ++samples;
            const double scale=1./std::min<uint32_t>(samples,32);
            us+=scale*(double(elapsed)-us);
            yield+=scale*(1.+accepted-yield);
        }
    };
    cell reference[4][4]{};
    cell mixed[4][3][3]{};
    cell direct[4][2][6]{};
    unsigned retries[4][3][3]{}, direct_retries[4][2][6]{};
    unsigned long long declines=0, shortened=0, direct_declines=0;
    bool use_direct(int b,int cls,int width,int ceiling) {
        const auto & copy=direct[b][cls][width];
        if (copy.samples<6 || ++direct_retries[b][cls][width]%32==0) return true;
        // A real, previously attained alternative must beat direct copying.
        // Never manufacture a wider MTP round to reach a high historical rate.
        for (int i=1;i<=ceiling && i<=3;++i) {
            const auto & mtp=reference[b][i];
            if (mtp.samples>=6 && mtp.yield*copy.us>1.10*copy.yield*mtp.us) {
                ++direct_declines;
                return false;
            }
        }
        return true;
    }
    static int band(size_t n) { return n<16384 ? 0 : n<65536 ? 1 : n<131072 ? 2 : 3; }
    int choose(int b,int requested,int prefix,int tail) {
        const auto & base=reference[b][requested];
        auto & full=mixed[b][prefix][tail];
        if (base.samples<6 || full.samples<4) return tail;
        if (++retries[b][prefix][tail]%32==0) return tail;
        // A shorter tail is chosen only if it has also been measured and
        // improves tokens/time over both the longer tail and the MTP control.
        if (tail==2) {
            const auto & short1=mixed[b][prefix][1];
            if (short1.samples>=4 && short1.yield*full.us>1.03*full.yield*short1.us &&
                short1.yield*base.us>base.yield*short1.us) { ++shortened; return 1; }
        }
        if (full.yield*base.us<0.98*base.yield*full.us) { ++declines; return 0; }
        return tail;
    }
};

// R3 only observes actual, confirmed continuations. It does not generate
// tokens. Layout detection requires literal non-alphanumeric ASCII pieces.
struct patterns {
    unsigned long long trials=0, hits=0, repeats=0, cycles=0;
    int run=0;
    token expected=-1;
    void observe(const index & h, bool layout) {
        const auto id=h.back67(0);
        if (id>=0 && expected>=0) { ++trials; hits+=id==expected; }
        expected=-1;
        if (!layout || id<0) { run=0; return; }
        run=std::min(24,run+1);
        for (int period=1;period*3<=run;++period) {
            int n=0;
            while (n<2*period && h.back67(n)==h.back67(n+period)) ++n;
            if (n==2*period) {
                expected=h.back67(period-1);
                if (period==1) ++repeats; else ++cycles;
                break;
            }
        }
    }
};

struct state {
    bool enabled=false, shadow=false, recycle=false, rejected=false, layout=false, adaptive=false;
    int after=0;
    bank candidates;
    cost prices;
    patterns format;
    unsigned long long probes[2]{}, matches[2]{}, rounds=0, prefix_offered=0, prefix_kept=0;
    unsigned long long tail_offered=0, tail_kept=0, reached=0, recycled=0, rejected_offers=0;
    int requested=0, prefix=0, tail=0, source=0, context=0, match=0, budget=0;
    int64_t started=0;
    int direct=0, cls=0;

    void clear_round() {
        requested=prefix=tail=source=context=match=budget=0;
        started=0;
        direct=cls=0;
    }

    void invalidate() {
        clear_round();
        enabled=false;
        candidates.table.clear();
        format.run=0;
        format.expected=-1;
    }

    void committed(const index & h,bool is_layout) {
        if (!enabled) return;
        if (layout) format.observe(h,is_layout);
        if (recycle) {
            const auto id=h.back67(0);
            if (id<0) candidates.boundary();
            else candidates.add(h,nullptr,0,id,true);
        }
    }

    // Return only deterministic candidates. Prefix length and its q are never
    // changed. A miss or cost veto leaves ordinary MTP generation untouched.
    int propose(const index & h,const token * p,int n,token * out,int room) {
        if (!enabled || prefix || !p || !out || room<1 || n<1 || n>2 || (after && n!=after) ||
            n+room>3 || requested!=n+room || budget<requested || h.back67(0)<0) return 0;
        for (int i=0;i<n;++i) if (p[i]<0) return 0;
        ++probes[n-1];
        int length=0;
        uint64_t collisions=0;
        int k=h.query67(p,n,out,room,length,collisions);
        int origin=k ? 1 : 0;
        if (recycle && length<=8) {
            int kind=0;
            const token cached=candidates.get(h,p,n,rejected,kind);
            if (cached>=0 && (!k || (out[0]!=cached && (kind==2 || length==8)))) {
                out[0]=cached; k=1; length=8; origin=kind;
            }
        }
        if (!k) return 0;
        ++matches[n-1];
        if (shadow) return 0;
        if (adaptive) k=prices.choose(context,requested,n,k);
        if (!k) return 0;
        prefix=n; tail=k; source=origin; match=length;
        return k;
    }

    // A verifier can end a round before reaching the deterministic segment.
    // Expose this denominator independently from token acceptance.
    void finish(int width,int accepted,int64_t elapsed) {
        if (!enabled || !requested || width<1 || width>3 || accepted<0 || accepted>width) return;
        if (!prefix) {
            if (adaptive && width==requested) prices.reference[context][width].add(accepted,elapsed);
            return;
        }
        if (prefix+tail!=width) return;
        ++rounds;
        prefix_offered+=prefix;
        prefix_kept+=std::min(prefix,accepted);
        reached+=accepted>=prefix;
        tail_offered+=tail;
        tail_kept+=std::max(0,accepted-prefix);
        recycled+=source==2;
        rejected_offers+=source==3;
        if (adaptive) prices.mixed[context][prefix][tail].add(accepted,elapsed);
    }

    void report(int req) const {
        std::fprintf(stderr,
            "Q4R_MIX67 req=%d enabled=%d shadow=%d after=%d adaptive=%d recycle=%d rejected=%d probes1=%llu probes2=%llu hits1=%llu hits2=%llu mixed=%llu prefix=%llu prefix_kept=%llu reached=%llu tail=%llu kept=%llu declines=%llu shortened=%llu direct_declines=%llu confirmed=%llu rejects=%llu collisions=%llu evicted=%llu recycled=%llu rejected_offers=%llu layout_probes=%llu layout_hits=%llu repeats=%llu cycles=%llu\n",
            req,int(enabled),int(shadow),after,int(adaptive),int(recycle),int(rejected),
            probes[0],probes[1],matches[0],matches[1],rounds,prefix_offered,prefix_kept,reached,
            tail_offered,tail_kept,prices.declines,prices.shortened,prices.direct_declines,candidates.confirmations,candidates.rejects,
            candidates.collisions,candidates.evictions,recycled,rejected_offers,format.trials,format.hits,
            format.repeats,format.cycles);
    }
};
}
