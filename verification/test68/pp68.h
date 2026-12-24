#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstring>

namespace q4r_pp68 {
// Explicit experimental opt-in. Older calibration switches retain ownership.
inline int mode() {
    const char *m=std::getenv("Q4R_TEST68");
    const char *v=std::getenv("Q4R_PP68");
    if ((m && std::strcmp(m,"1")) || !v) return 0;
    return !std::strcmp(v,"1") ? 1 : !std::strcmp(v,"shadow") ? 2 : 0;
}
inline bool manual() {
    const char *c=std::getenv("Q4R_NANO_CHECK67");
    return std::getenv("Q4R_PP67") || std::getenv("Q4R_PP_COST67") ||
        std::getenv("Q4R_PP_TIME67") || (c && !std::strcmp(c,"1"));
}
// Shifts a short residual towards a terminal full 1024- or 2048-row tile.
// Two positive lengths, each <=2048. Never increase either batch cap.
inline int alternative(int n) {
    return n<=2048 || n>=4096 ? 2048 : n-(n<3072 ? 1024 : 2048);
}
struct samples {
    int a[3]={}, count=0;
    void put(int us) {
        a[0]=a[1]; a[1]=a[2]; a[2]=us;
        if (count<3) ++count;
    }
    int median() const {
        if (count<3) return 0;
        const int hi=a[0]>a[1] ? a[0] : a[1], lo=a[0]+a[1]-hi;
        return a[2]<lo ? lo : a[2]>hi ? hi : a[2];
    }
    bool stable() const {
        const int64_t med=median();
        for (int us:a) if (10LL*us < 8*med || 10LL*us > 12*med) return false;
        return med>0;
    }
};
struct history {
    int start=-1,n=0;
    samples base,trial;
    unsigned decisions=0;
    bool better() const {
        return base.stable() && trial.stable() && int64_t(trial.median())*100<=int64_t(base.median())*95;
    }
};
struct selection {
    int phase=0,limit=2048,base_n=0,trial_n=0,base_us=0,trial_us=0;
};
// Lives in server_context_impl, reset on model load. One split slot only.
// No prompts, token IDs, model handles or cross-server state in the table.
struct planner {
    history table[16];
    unsigned next=0;
    history *active=nullptr;
    int request=-1, first=0, partial=0, arm=0;
    void cancel() { active=nullptr; arm=partial=0; request=-1; }
    selection choose(int req,int start,int remaining,bool safe,bool apply) {
        cancel();
        if (!safe || !apply || req<0 || start<0 || start>0x7fffffff-4096 ||
            remaining<=2048 || remaining>=4096) return {};
        history *h=nullptr;
        for(auto &entry:table) if(entry.start==start && entry.n==remaining) { h=&entry; break; }
        if(!h) {
            h=&table[(next++)%16];
            *h=history{};
            h->start=start;
            h->n=remaining;
        }
        selection s;
        s.base_n=h->base.count; s.trial_n=h->trial.count;
        s.base_us=h->base.median(); s.trial_us=h->trial.median();
        // AB BA AB followed by conservative selection. No extrapolation across lengths.
        const int completed=s.base_n+s.trial_n;
        if(completed<6) {
            s.phase=(completed==1 || completed==2 || completed==5) ? 2 : 1;
            arm=s.phase;
        } else {
            s.phase=h->better() ? 3 : 4;
            // Occasional paired refresh. A slower or unstable median reverts to 2048.
            const auto idx=(++h->decisions)%16;
            if(idx==15) { s.phase=1; arm=1; }
            if(idx==0) { s.phase=2; arm=2; }
        }
        if(s.phase==2 || s.phase==3) s.limit=alternative(remaining);
        if(arm) { active=h; request=req; first=s.limit; }
        return s;
    }
    int probe(int req,int pos,int rows,bool final) {
        if(!active) return 0;
        if(req!=request || final!=(partial!=0) ||
            pos!=active->start+(final ? first : 0) || rows!=(final ? active->n-first : first)) cancel();
        return arm;
    }
    void finish(int req,int pos,int last,int rows,bool final,int64_t us) {
        if (!probe(req,pos,rows,final) || int64_t(last)-pos+1!=rows || us<=0 || us>99999999) {
            cancel(); return;
        }
        if (!final) { partial=int(us); return; }
        (arm==1 ? active->base : active->trial).put(partial+int(us));
        cancel();
    }
};
}
