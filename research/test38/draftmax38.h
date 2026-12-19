#pragma once
#include <cstdlib>
#include <cstring>

// Never infer precedence from a larger number. By default the upstream parser
// wins. Only an explicit first-value choice resolves the known 3/4 ambiguity.
struct q4r_draftmax38 {
    int count = 0, first = -1, last = -1;
    bool conflict = false;
    void observe(int value) {
        if (!count) first = value;
        last = value;
        conflict |= value != first;
        ++count;
    }
    bool prefer_first(const char * policy, bool mtp, int minimum, int parsed) const {
        return policy && std::strcmp(policy,"first")==0 && mtp && count==2 && parsed==last &&
                minimum>=0 && minimum<=first && ((first==4 && last==3) || (first==3 && last==4));
    }
};
