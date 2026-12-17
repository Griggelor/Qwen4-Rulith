namespace q4r_auto28 {
// Only the native sampler which records the exact proposal law can opt
// into the probabilistic path. A fixed seed never learns from elapsed time.
static bool request(bool probabilistic, bool native, float temp, bool fixed) {
    return temp == 0.0f || (temp > 0.0f && !fixed && (!probabilistic || native));
}
static const char * gate(bool family, bool pure, bool gpu, int slots, int minimum, int maximum,
                         bool synthetic, bool dual, bool enabled) {
    if (!enabled) return "disabled";
    if (!family) return "family";
    if (!gpu) return "placement";
    if (dual) return "dual";
    if (!pure) return "proposer";
    if (slots!=1) return "slots";
    if (minimum<0 || minimum>1 || maximum<2 || maximum>3) return "bounds";
    if (synthetic) return "synthetic";
    return nullptr;
}
// Use empirical emitted tokens / elapsed ms. Keep an incumbent distinct
// from the last probe. Otherwise the final probe can win a near tie simply
// because it ran last. Prefer depth 2 as the initial reference.
static int winner(const double * rate, int top, int held) {
    const int base=held>=1 && held<=top ? held : std::min(2,top);
    int best=base;
    for (int i=1;i<=top;++i) if (rate[i]>rate[best]) best=i;
    return rate[best]>rate[base]*1.03 ? best : base;
}
} // namespace q4r_auto28
