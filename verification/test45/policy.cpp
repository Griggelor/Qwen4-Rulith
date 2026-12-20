#include "../../research/test45/policy45.h"
#include <cassert>
#include <cstdint>
#include <iostream>
using q4r45::arm;
using q4r45::policy;

int main() {
  policy p;
  for (int cap = -2; cap <= 10; ++cap)
    for (int i = 0; i != 100; ++i) {
      int w = p.choose(arm::mtp, cap);
      assert(w >= 0 && w <= (cap < 0 ? 0 : cap > 7 ? 7 : cap));
      p.record(w ? arm::mtp : arm::ar, w, 0, 1, 100 + 10 * w);
    }
  assert(p.choose(arm::mtp, 0) == 0);
  assert(p.choose(arm::ar, 7) == 0);
  assert(p.choose(arm::skip, 7) == 0);
  p.reset();
  // Deterministic phase changes: both regressions and recoveries must be
  // discovered despite low-frequency probes of cooled-down choices.
  int late_fast = 0, late_ar = 0, recovered = 0;
  for (int t = 0; t < 9000; ++t) {
    int w = p.choose(arm::mtp, 3);
    if (t >= 2500 && t < 3000 && w == 2) ++late_fast;
    if (t >= 5500 && t < 6000 && w == 0) ++late_ar;
    if (t >= 8500 && w == 1) ++recovered;
    int cost = 100;
    if (t < 3000) cost = w == 2 ? 40 : w == 0 ? 100 : 130;
    else if (t < 6000) cost = w == 0 ? 70 : 150;
    else cost = w == 1 ? 35 : w == 0 ? 100 : 150;
    p.record(w ? arm::mtp : arm::ar, w, 0, 1, cost);
  }
  assert(late_fast > 400 && late_ar > 400 && recovered > 400);
  p.reset();
  // Lookup total includes search cost. Sources and widths remain independent.
  for (int t = 0; t < 5000; ++t) {
    int w = p.choose(arm::dflash, 2);
    bool a = p.use(arm::lex, 2, arm::dflash, 2);
    assert(a == p.use(arm::lex, 2, arm::dflash, 2));
    if (a) p.record(arm::lex, 2, 1, 2, t < 2500 ? 60 : 400);
    else p.record(w ? arm::dflash : arm::ar, w, 0, 1, w ? 80 : 100);
  }
  int selected = 0;
  for (int t = 0; t < 500; ++t) {
    int w = p.choose(arm::dflash, 2);
    if (p.use(arm::lex, 2, arm::dflash, 2)) {
      ++selected;
      p.record(arm::lex, 2, 1, 2, 400);
    } else p.record(w ? arm::dflash : arm::ar, w, 0, 1, w ? 80 : 100);
  }
  assert(selected < 30);
  assert(!p.use(arm::ar, 1, arm::mtp, 7));
  assert(!p.use(arm::lex, 0, arm::mtp, 7));
  assert(!p.use(arm::lex, 8, arm::mtp, 7));
  p.reset();
  // Empty or truncated proposals still complete calibration at the requested
  // width, and invalid enum values never index the table.
  assert(p.choose(arm::mtp, 2) == 0);
  p.record(arm::ar, 0, 0, 1, 100);
  assert(p.choose(arm::mtp, 2) == 1);
  p.record_requested(arm::mtp, 1, 0, 0, 1, 90);
  assert(p.choose(arm::mtp, 2) == 2);
  p.record_requested(arm::mtp, 2, 1, 1, 1, 80);
  for (int i = 0; i < 10; ++i) assert(p.choose(arm::mtp, 2) == 2);
  assert(p.choose(static_cast<arm>(100), 7) == 0);
  assert(p.choose(arm::lex, 7) == 0);
  assert(!p.use(static_cast<arm>(-1), 1, arm::mtp, 2));
  assert(!p.use(arm::mtp, 1, arm::mtp, 2));
  // First rare opportunity is tried, then a later sparse opportunity
  // eventually probes the cooled-down source without a phase alignment.
  assert(p.use(arm::skip, 3, arm::mtp, 2));
  p.record(arm::skip, 3, 0, 1, 1000);
  assert(!p.use(arm::skip, 3, arm::mtp, 2));
  for (int i = 0; i < 1000; ++i) p.choose(arm::mtp, 2);
  assert(p.use(arm::skip, 3, arm::mtp, 2));
  p.reset();
  assert(p.choose(arm::mtp, 7) == 0);
  std::cout << "policy45 tests passed\n";
}
