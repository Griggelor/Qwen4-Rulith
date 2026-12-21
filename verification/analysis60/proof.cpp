#include "q4r_test60.h"
#include <cassert>

int main() {
    q4r_test60_proof p;
    p.implicit_prefill = p.no_explicit_flags = p.exact_empty_placeholder = true;
    p.exact_prior_text = p.call_block_valid = true;
    p.calls = {"a", "b"}; p.results = {"b", "a"};
    assert(q4r_test60_can_recover(p));
    auto single = p; single.calls = {"a"}; single.results = {"a"}; assert(q4r_test60_can_recover(single));
    auto t = p; t.results.pop_back(); assert(!q4r_test60_can_recover(t));
    t = p; t.results[0] = "unknown"; assert(!q4r_test60_can_recover(t));
    t = p; t.calls = {"a", "a"}; t.results = {"a", "a"}; assert(!q4r_test60_can_recover(t));
    t = p; t.calls = {"", "b"}; t.results = {"", "b"}; assert(!q4r_test60_can_recover(t));
    t = p; t.no_explicit_flags = false; assert(!q4r_test60_can_recover(t));
    t = p; t.implicit_prefill = false; assert(!q4r_test60_can_recover(t));
    t = p; t.exact_empty_placeholder = false; assert(!q4r_test60_can_recover(t));
    t = p; t.exact_prior_text = false; assert(!q4r_test60_can_recover(t));
    t = p; t.call_block_valid = false; assert(!q4r_test60_can_recover(t));
    t = p; t.calls.clear(); t.results.clear(); assert(!q4r_test60_can_recover(t));
}
