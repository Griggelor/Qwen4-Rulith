#include "flash41.h"
#include <cassert>
#include <vector>
struct lookup {
    std::vector<int> seen; int invalidations=0;
    int find(const std::vector<int>& ids, int, int) { seen=ids; return 0; }
    void invalidate() { ++invalidations; }
};
struct chat { int invalidations=0; void invalidate(){++invalidations;} };
int main() {
    q4r41::history h; h.active=true; lookup l; chat c;
    std::vector<int> tokens(15,1); tokens[5]=-1; tokens[10]=99;
    auto valid=[](int t) { return t>=0 && t<50; };
    h.find(tokens,1,3,valid,l,c);
    assert(l.seen.size()==15 && l.seen[5]==-1 && l.seen[10]==-1);
    assert(h.media==1 && h.boundaries==2);
    tokens.resize(13); h.find(tokens,1,3,valid,l,c);
    assert(l.invalidations==1 && c.invalidations==1 && l.seen.size()==13);
}
