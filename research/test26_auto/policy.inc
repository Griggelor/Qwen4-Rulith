namespace q4r_auto26 {
static bool flash(const char * arch, int layers, int embd, int heads, int kv) {
    return std::strcmp(arch,"qwen4exp")==0 && layers==48 && embd==2560 && heads==24 && kv==2;
}
static bool eligible(bool family, bool pure, int slots, int minimum, int maximum, bool synthetic,
                     bool probabilistic, bool dual) {
    return family && pure && slots==1 && minimum>=0 && minimum<=1 && maximum>=2 && maximum<=3 &&
           !synthetic && !probabilistic && !dual;
}
static int ceiling(int configured, int runtime, int table, int remaining) {
    return std::min({3,configured,runtime,table,remaining});
}
static int probe(int top, const int * counts) {
    // MTP2 first. Test once per block, even for an all-rejected draft.
    for (int d : {2,3,1}) if (d<=top && counts[d]<8) return d;
    return -1;
}
}
