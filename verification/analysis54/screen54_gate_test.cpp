#include "screen54-shadow-gate.h"
#include <cassert>
int main() {
    using screen54::graph_gate;
    assert(graph_gate(true,false,false,1,1,1,1,true,true));
    assert(!graph_gate(false,false,false,1,1,1,1,true,true));
    assert(!graph_gate(true,true,false,1,1,1,1,true,true));
    assert(!graph_gate(true,false,true,1,1,1,1,true,true));
    assert(!graph_gate(true,false,false,2,1,1,1,true,true));
    assert(!graph_gate(true,false,false,1,2,1,1,true,true));
    assert(!graph_gate(true,false,false,1,1,2,1,true,true));
    assert(!graph_gate(true,false,false,1,1,1,2,true,true));
    assert(!graph_gate(true,false,false,1,1,1,1,false,true));
    assert(!graph_gate(true,false,false,1,1,1,1,true,false));
}
