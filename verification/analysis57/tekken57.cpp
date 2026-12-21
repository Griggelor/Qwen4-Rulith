#include "unicode.h"
#include <cassert>
#include <iostream>
#include <random>
#include <string>
#include <vector>

static const std::string pattern = "[^\\r\\n\\p{L}\\p{N}]?((?=[\\p{L}\\p{M}])([^a-z]))*((?=[\\p{L}\\p{M}])([^A-Z]))+|[^\\r\\n\\p{L}\\p{N}]?((?=[\\p{L}\\p{M}])([^a-z]))+((?=[\\p{L}\\p{M}])([^A-Z]))*|\\p{N}{1,3}(?=(?:\\p{N}{3})*(?!\\p{N}))|\\p{N}{1,2}| ?[^\\s\\p{L}\\p{N}]+[\\r\\n/]*|\\s*[\\r\\n]+|\\s+(?!\\S)|\\s+";

static void check(const std::string & input) {
    auto got = unicode_regex_split(input, {pattern}, false);
    // Adding an empty noncapturing group leaves the regex language unchanged and
    // bypasses the exact-pattern dispatch, exercising the original fallback.
    auto baseline = unicode_regex_split(input, {"(?:" + pattern + ")(?:)"}, false);
    auto got_segmented = unicode_regex_split(input, {"[^\\n]+|[\\n]+", pattern}, false);
    auto baseline_segmented = unicode_regex_split(input, {"[^\\n]+|[\\n]+", "(?:" + pattern + ")(?:)"}, false);
    if (got != baseline || got_segmented != baseline_segmented) {
        std::cerr << "mismatch input:";
        for (auto c : input) std::cerr << ' ' << std::hex << (unsigned)(unsigned char)c;
        std::cerr << "\nactual:"; for (auto & x: got) std::cerr << ' ' << x.size();
        std::cerr << "\nexpected:"; for (auto & x: baseline) std::cerr << ' ' << x.size();
        std::cerr << '\n'; std::exit(1);
    }
}
int main() {
    std::vector<std::string> symbols = {"a", "B", "Z", "z", "0", "9", " ", "\t", "\r", "\n", "/", "!", "_", "é", "中", "́", "٢", "💬", " ", std::string(1,'\0')};
    for (const auto & a : symbols) for (const auto & b : symbols) for (const auto & c : symbols) check(a+b+c);
    std::mt19937 rng(57);
    for (int i=0;i<20000;i++) { std::string s; for (unsigned j=0,n=rng()%45;j<n;j++) s+=symbols[rng()%symbols.size()]; check(s); }
    for (auto s : {"1234567", "  !/\n  a", "ABCabc", "áB", "👁[image:123456]", "\n \n \t"}) check(s);
    std::string long_text;
    for (int i=0;i<5000;i++) long_text += "User: Look at [image:1234567890] 💬 中文\nAssistant: hello!\n";
    for (char ch : {'A', 'a', '1', ' ', '!'}) long_text += std::string(150000, ch);
    auto result = unicode_regex_split(long_text, {pattern}, false);
    std::string joined; for (const auto & part : result) joined += part;
    assert(joined == long_text);
    std::cout << "Passed baseline comparisons and " << long_text.size() << "-byte stress test\n";
}
