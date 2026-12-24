#pragma once
#include <cstdlib>
#include <cstring>
#include <cstdint>
namespace q4r_pp67 {
// A measured profile is specific to the device, batch geometry and workload.
// Each entry gives the median nonterminal and terminal microseconds (0=unknown).
struct profile {
    int first[2049]={},last[2049]={};
    bool valid=false;
    static int field(const char *& s, int bound) {
        if (!s || *s<'0' || *s>'9') return -1;
        int n=0;
        while (*s>='0' && *s<='9') {
            n=n*10+(*s++-'0');
            if (n>bound) return -1;
        }
        return n;
    }
    explicit profile(const char * s) {
        if (!s || !*s) return;
        for (;;) {
            int n=field(s,2048);
            if (n<=0 || first[n] || last[n] || *s++!=':') return;
            int a=field(s,99999999);
            if (a<0 || *s++!=':') return;
            int b=field(s,99999999);
            if (b<0 || !(a||b)) return;
            first[n]=a; last[n]=b;
            if (!*s) break;
            if (*s++!=',') return;
        }
        valid=first[2048]>0;
    }
    int choose(int n,bool safe) const {
        if (!safe || n<=2048 || n>=4096 || !valid || !last[n-2048]) return 2048;
        int best=2048,us=first[2048]+last[n-2048];
        // Strict improvement only. On equal cost prefer the longest first piece.
        for(int i=2047;i>=n-2048;--i) {
            if (!first[i] || !last[n-i]) continue;
            const int sum=first[i]+last[n-i];
            if (sum<us) {best=i;us=sum;}
        }
        return best;
    }
};
}
