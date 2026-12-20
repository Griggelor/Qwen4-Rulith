#pragma once
#include <algorithm>
#include <cstdlib>
#include <cstring>

namespace q4r_copy43 {
inline bool active(const char * name) {
    const char * s = std::getenv(name);
    return !s || !std::strcmp(s,"1");
}
inline int maximum(const char * s) {
    return !s ? 7 : s[0]>='1' && s[0]<='7' && !s[1] ? s[0]-'0' : 0;
}
// Zero selects Test42. The older extension can still be disabled separately.
inline int setting() {
    static const int limit = active("Q4R_COPY43") && active("Q4R_COPY42") &&
            active("Q4R_PROFILE") && active("Q4R_TEST32") && active("Q4R_LOOKUP32") ?
            std::min(maximum(std::getenv("Q4R_COPY43_MAX")),maximum(std::getenv("Q4R_COPY42_MAX"))) : 0;
    return limit;
}
inline unsigned reserve(int limit, unsigned family, unsigned depth, unsigned batch, unsigned ubatch) {
    if (limit<=0 || !depth || !family || !batch) return 0;
    return std::min({unsigned(limit),family,batch-1,(ubatch ? ubatch : batch)-1});
}
// Positive model depths authorize a search. Only exact, independently
// verified text may use the additional rows. Respect zero at every level.
inline int capacity(int limit, int configured, int initialized, int runtime, int table,
                    int remaining, int batch, int ubatch, int target, int draft,
                    int family, int outputs) {
    if (std::min({configured,initialized,runtime,table,batch,ubatch,outputs})<=0) return 0;
    return std::max(0,std::min({limit,7,remaining,batch-1,ubatch-1,target,draft,family,outputs-1}));
}
}
