#include "nano62.h"
#include <cassert>
#include <cstdlib>
int main() {
    unsetenv("Q4R_TEST62"); unsetenv("Q4R_NANO_TABLE62"); unsetenv("Q4R_NANO_CLONE62");
    assert(q4r_nano62::enabled());
    assert(q4r_nano62::admission_overrides(false, false, false));
    assert(!q4r_nano62::admission_overrides(false, true, false));
    setenv("Q4R_NANO_TABLE62", "1", 1);
    assert(q4r_nano62::admission_overrides(false, true, true));
    assert(!q4r_nano62::admission_overrides(true, true, true));
    assert(q4r_nano62::ceiling(5, 4, 3, 2, 1)==1);
    assert(q4r_nano62::ceiling(5, 4, 3, 0, 5)==0);
    assert(q4r_nano62::ceiling(5, 4, -1, 3, 5)==0);
    assert(q4r_nano62::clone_opt_in(true, false));
    assert(!q4r_nano62::clone_opt_in(true, true));
    setenv("Q4R_NANO_CLONE62", "0", 1);
    assert(!q4r_nano62::clone_opt_in(true, false));
    setenv("Q4R_TEST62", "0", 1);
    assert(!q4r_nano62::enabled());
    assert(!q4r_nano62::table_opt_in());
    assert(!q4r_nano62::clone_opt_in(true, false));
}
