#ifndef Q4R45_POLICY45_H
#define Q4R45_POLICY45_H

#include <cstdint>

namespace q4r45 {
enum class arm { ar = 0, mtp = 1, dflash = 2, exact = 3, lex = 4,
                 phrase = 5, skip = 6, counter = 7, consensus = 8 };

// Costs are wall-clock microseconds per emitted token, including all work.
struct policy {
 private:
  struct observation {
    double cost = 0;
    unsigned count = 0;
    unsigned failures = 0;
    std::uint64_t last_sample = 0;
  };
  observation data_[9][8]{};
  std::uint64_t tick_ = 0;
  unsigned probe_[9]{};
  int last_model_ = -1;
  int last_width_ = 0;
  int last_cap_ = 0;

  static int index(arm a) { return static_cast<int>(a); }
  static bool valid(int i) { return i >= 0 && i < 9; }
  static bool model_arm(int i) { return i == 1 || i == 2; }
  static bool dictionary_arm(int i) { return i >= 3 && i <= 8; }
  static int limit(int cap) { return cap < 0 ? 0 : (cap > 7 ? 7 : cap); }
  double reference(int model, int cap) const {
    // Compare against the choice for this slot, when available. Otherwise
    // use the best measured eligible model or AR cost.
    if (model_arm(model) && model == last_model_ && last_width_ <= cap) {
      const observation &o = data_[last_width_ ? model : 0][last_width_];
      if (o.count) return o.cost;
    }
    double best = data_[0][0].count ? data_[0][0].cost : 0;
    if (model_arm(model)) {
      for (int w = 1; w <= cap; ++w) {
        const observation &o = data_[model][w];
        if (o.count && (!best || o.cost < best)) best = o.cost;
      }
    }
    return best;
  }
 public:
  // The resident pair controller already chose a driver and a width.
  int follow(arm model, int cap) {
    ++tick_;
    last_model_=index(model);
    last_cap_=last_width_=model_arm(last_model_)?limit(cap):0;
    return last_width_;
  }
  int choose(arm model, int cap) {
    ++tick_;
    const int m = index(model);
    cap = limit(cap);
    last_model_ = m;
    last_width_ = 0;
    last_cap_ = cap;
    if (!cap || !model_arm(m)) return 0;
    // Calibrate AR and each allowed depth. If a call is not recorded, it
    // remains uncalibrated; the caller must record every executed slot.
    if (!data_[0][0].count) return 0;
    for (int w = 1; w <= cap; ++w) {
      if (!data_[m][w].count) { last_width_ = w; return w; }
    }
    // A cooled-down option is tried occasionally, including AR. The rolling
    // cursor makes every depth eligible again as workloads change.
    if (tick_ % 16 == 0) {
      const int w = static_cast<int>(probe_[m]++ % (cap + 1));
      last_width_ = w;
      return w;
    }
    double best = data_[0][0].cost;
    for (int w = 1; w <= cap; ++w) {
      if (data_[m][w].cost < best) {
        best = data_[m][w].cost;
        last_width_ = w;
      }
    }
    return last_width_;
  }

  // Read-only: repeated calls with the same arguments and state agree.
  bool use(arm source, int width, arm model, int model_cap) const {
    const int s = index(source), m = index(model);
    if (!dictionary_arm(s) || width < 1 || width > 7) return false;
    const observation &o = data_[s][width];
    // The first opportunity is sampled; subsequent calls allow an
    // unmeasured model choice to execute so calibration can progress.
    if (!o.count) return true;
    if (model_arm(m) && m == last_model_ && last_width_ <= limit(model_cap) &&
        !data_[last_width_ ? m : 0][last_width_].count) return false;
    const double baseline = reference(m, limit(model_cap));
    if (baseline > 0 && o.cost < baseline) return true;
    // An expired cooldown stays expired until this candidate is sampled.
    // Thus even candidates that appear infrequently eventually get a probe.
    const std::uint64_t delay = std::uint64_t{8} << o.failures;
    return tick_ - o.last_sample >= delay;
  }

  // Attribute the result to the requested width, even if fewer tokens (or
  // none) were actually offered. accepted refers to the offered width.
  void record_requested(arm source, int requested, int offered, int accepted,
                        int emitted, std::int64_t total_us) {
    const int s = index(source);
    if (!valid(s) || emitted <= 0 || total_us <= 0 || requested < 0 ||
        requested > 7 || offered < 0 || offered > requested ||
        (s == 0 ? requested != 0 : requested == 0) ||
        accepted < 0 || accepted > offered) return;
    observation &o = data_[s][requested];
    const double sample = static_cast<double>(total_us) / emitted;
    if (dictionary_arm(s)) {
      const double baseline = reference(last_model_, last_cap_);
      if (baseline > 0 && sample >= baseline) {
        if (o.failures < 6) ++o.failures;
      } else {
        o.failures = 0;
      }
    }
    if (!o.count) o.cost = sample;
    else o.cost += 0.2 * (sample - o.cost);
    o.last_sample = tick_;
    if (o.count != ~0u) ++o.count;
  }
  void record(arm source, int width, int accepted, int emitted,
              std::int64_t total_us) {
    record_requested(source, width, width, accepted, emitted, total_us);
  }
  void reset() { *this = policy{}; }
};
}  // namespace q4r45
#endif
