#include "tools/server/profile53.h"
#include <cassert>
#include <map>
#include <string>

using namespace q4r_profile53;

static std::map<std::string, std::string> flags(selection s, std::map<std::string, std::string> env = {}) {
    assert(apply(s, [&](const char * name, bool enabled) {
        if (enabled && !env.count(name)) env[name] = "1";
        return true;
    }));
    return env;
}

int main() {
    auto nano = flags(select(-1, -1, -1, true, false, false, false));
    assert(nano.size() == 7 && nano.count("Q4R_NANO_MASK49") && nano.count("Q4R_NANO_Q849"));
    assert(nano.count("Q4R_MATCH49") && nano.count("Q4R_DEPTH47") && nano.count("Q4R_PAUSE43") && nano.count("Q4R_NANO46"));
    auto muse = flags(select(1, 1, 0, false, true, false, false));
    assert(muse.size() == 5 && muse.count("Q4R_MUSE39_ADAPT") && muse.count("Q4R_PAUSE43"));
    auto flash = flags(select(-1, -1, -1, false, false, true, false));
    assert(flash.size() == 3 && !flash.count("Q4R_DUAL52"));
    assert(flags(select(-1, -1, -1, false, false, true, true)).count("Q4R_DUAL52"));
    assert(flags(select(-1, -1, -1, false, false, false, true)).empty());
    assert(flags(select(0, -1, -1, true, false, false, false)).empty());
    assert(flags(select(-2, -1, -1, true, false, false, false)).empty());
    assert(flags(select(-1, 0, -1, true, false, false, false)).empty());
    assert(flags(select(-1, -1, 1, true, false, false, false)).empty());
    auto overridden = flags(select(-1, -1, -1, true, false, false, false),
                            {{"Q4R_NANO_MASK49", "0"}, {"Q4R_MATCH49", "invalid"}});
    assert(overridden.at("Q4R_NANO_MASK49") == "0" && overridden.at("Q4R_MATCH49") == "invalid");
    assert(!apply(select(-1, -1, -1, true, false, false, false), [](const char *, bool enabled) { return !enabled; }));
}
