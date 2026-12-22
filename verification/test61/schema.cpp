#include "../../../engine61/tools/server/toolcheck61.h"
#include <cassert>
#include <iostream>
#include <string>

static void ok(const std::string & a, const std::string & s) { const char * r=q4r_tool61::check(a,s); if(r) { std::cerr << "unexpected rejection: " << r << '\n'; std::abort(); } }
static void bad(const std::string & a, const std::string & s) { if(!q4r_tool61::check(a,s)) { std::cerr << "unexpected acceptance\n"; std::abort(); } }
int main() {
    const std::string schema=R"({"type":"object","required":["formula"],"properties":{"formula":{"type":"string"},"mode":{"enum":["a","b"]},"nested":{"type":"object","required":["x"],"properties":{"x":{"type":"integer"}}},"values":{"type":"array","items":{"type":["number","null"]}}},"additionalProperties":false})";
    ok(R"({"formula":"2 * x + 3"})",schema);
    ok(R"({"formula":"\uD83D\uDE00","nested":{"x":1.0},"values":[1,null,-3.2e2],"mode":"a"})",schema);
    bad(R"({})",schema); bad(R"({"formula":1})",schema); bad(R"({"formula":"x","mode":"c"})",schema);
    bad(R"({"formula":"x","nested":{}})",schema); bad(R"({"formula":"x","nested":{"x":1.1}})",schema);
    bad(R"({"formula":"x","values":[true]})",schema); bad(R"({"formula":"x","extra":1})",schema);
    bad(R"({"formula":"x","formula":"y"})",schema); bad(R"({"formula":"x","\u0066ormula":"y"})",schema);
    bad(R"({"formula":"\q"})",schema); bad(R"({"formula":"\uD800"})",schema); bad(R"({"formula":"x"} garbage)",schema);
    bad(R"({"formula":"x",})",schema); bad(R"([])",schema); bad(R"({"x":01})",R"({})");
    bad(std::string("{\"x\":\"")+char(0xc0)+char(0x80)+"\"}","{}");
    ok(R"({"x":1.00})",R"({"properties":{"x":{"enum":[1]}}})");
    bad(R"({"x":9007199254740993})",R"({"properties":{"x":{"enum":[9007199254740992]}}})");
    ok(R"({"x":1})",R"({"oneOf":[{"required":["x"]},{"required":["y"]}]})");
    bad(R"({"x":1,"y":2})",R"({"oneOf":[{"required":["x"]},{"required":["y"]}]})");
    bad(R"({"x":1})",R"({"properties":{"x":{"minimum":2}}})");
    ok(R"({"x":2})",R"({"$defs":{"X":{"type":"integer","minimum":2}},"properties":{"x":{"$ref":"#/$defs/X"}}})");
    bad(R"({"x":1})",R"({"$defs":{"X":{"type":"integer","minimum":2}},"properties":{"x":{"$ref":"#/$defs/X"}}})");
    bad(R"({"x":1})",R"({"properties":{"x":{"$ref":"#/$defs/X"}}})");
    bad(R"({})",R"({"$defs":{"X":{"not":{"$ref":"#/$defs/X"}}},"$ref":"#/$defs/X"})");
    ok(R"({"x":"😀a","v":[1,2]})",R"({"properties":{"x":{"minLength":2,"maxLength":2},"v":{"minItems":2,"maxItems":2}}})");
    bad(R"({"x":"😀"})",R"({"properties":{"x":{"minLength":2}}})");
    bad(R"({"x":9007199254740992})",R"({"properties":{"x":{"minimum":9007199254740993}}})");
    bad(R"({"x":-1.1})",R"({"properties":{"x":{"exclusiveMaximum":-1.1}}})");
    bad(R"({})",R"({"type":"object","required":["x","x"]})");
    bad(R"({})",R"({"type":"object","type":"array"})");
    ok(R"({"optional":null})",R"({"type":"object","properties":{"optional":{"type":["string","null"]}}})");
    bad(std::string(1048577,' '),"{}");
    std::cout << "schema61 PASS\n";
}
