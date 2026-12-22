// Diagnostic for the shipped Test60 sources. No model, network or tool execution.
// Feed synthetic completions into the server's own chat session and delta encoder.
#include "server-task.h"
#include "server-chat.h"
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>

namespace {
struct call {
    std::string name, args, appended;
};
using calls = std::vector<call>;

bool matches(const calls & got, const calls & ref, bool concat = false) {
    if (got.size() != ref.size()) return false;
    for (size_t i = 0; i < ref.size(); ++i) {
        if ((concat ? got[i].appended : got[i].name) != ref[i].name) return false;
        try {
            if (json::parse(got[i].args).dump() != json::parse(ref[i].args).dump()) return false;
        } catch (const std::exception &) {
            return false;
        }
    }
    return true;
}
struct fixture {
    std::string label, text;
    calls expected; // empty if input deliberately malformed or outside the tool schema
};
struct stats {
    int total=0, parsed=0, latest=0, concat=0, exceptions=0, calls_end=0, streamed=0, json_end=0;
};
void trial(const common_chat_session & seed, const fixture & f, const std::vector<std::string> & parts, stats & s) {
    ++s.total;
    task_result_state state(seed);
    calls wire;
    auto step = [&](const std::string & part, bool partial) {
        std::vector<common_chat_msg_diff> diffs;
        state.update_chat_msg(common_chat_input(part), partial, diffs);
        for (const auto & d : diffs) {
            const auto delta = server_chat_msg_diff_to_json_oaicompat(d);
            if (!delta.contains("tool_calls")) continue;
            const auto & tc = delta.at("tool_calls").at(size_t(0));
            size_t i = tc.at("index").get<size_t>();
            if (i > 8) throw std::runtime_error("bad index");
            if (wire.size() <= i) wire.resize(i+1);
            if (!tc.contains("function")) continue;
            const auto & fn = tc.at("function");
            if (fn.contains("name")) {
                wire[i].name = fn.at("name").get<std::string>();
                wire[i].appended += wire[i].name;
            }
            if (fn.contains("arguments")) wire[i].args += fn.at("arguments").get<std::string>();
        }
    };
    try {
        for (const auto & p : parts) step(p, true);
        step(parts.empty() ? f.text : "", false);
        calls final;
        for (const auto & tc : state.chat_msg.tool_calls) final.push_back({tc.name,tc.arguments,{}});
        s.calls_end += !final.empty();
        if (final.size() == 1) {
            try { s.json_end += json::parse(final[0].args).is_object(); }
            catch (const std::exception &) {}
        }
        if (!f.expected.empty()) {
            s.parsed += matches(final, f.expected);
            s.latest += matches(wire, f.expected);
            s.concat += matches(wire, f.expected, true);
        }
    } catch (const std::exception &) { ++s.exceptions; }
    s.streamed += !wire.empty();
}
void report(const std::string & name, const char * mode, const stats & s) {
    std::cout << "PROBE61 case=" << name << " mode=" << mode << " n=" << s.total
              << " parsed=" << s.parsed << " latest=" << s.latest << " concat=" << s.concat
              << " final_call=" << s.calls_end << " final_object=" << s.json_end
              << " any_delta=" << s.streamed << " exception=" << s.exceptions << std::endl;
}
}
int main(int argc, char ** argv) {
    if (argc != 2) return 2;
    std::ifstream file(argv[1], std::ios::binary);
    if (!file) return 3;
    const std::string src((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
    auto tmpls = common_chat_templates_init(nullptr, src);
    common_chat_templates_inputs in;
    common_chat_msg u;
    u.role = "user";
    u.content = "Update the synthetic sensor.";
    in.messages.push_back(u);
    in.reasoning_format = COMMON_REASONING_FORMAT_DEEPSEEK;
    in.parallel_tool_calls = true;
    const std::string schema = R"({"type":"object","properties":{"formula":{"type":"string"},"meta":{"type":"object","properties":{"v":{"type":"array","items":{"type":"number"}},"on":{"type":"boolean"}}}},"required":["formula"]})";
    const std::string a="home-assistant__write", b=a+"_sensor", c="set_sensor";
    for (const auto & name : {a,b,c}) in.tools.push_back({name,"Update a test sensor",schema});
    const common_chat_session seed(tmpls.get(),nullptr,in);
    std::cout << "PROBE61 format=" << int(seed.format()) << " grammar_bytes=" << seed.grammar().size() << std::endl;
    const std::string val=R"({"formula":"{{ value | float * 2 }}\n\"x\": {a}\\tmp\u00b0","meta":{"v":[0,1.25,-2],"on":true}})";
    const std::string simple=R"({"formula":"value*2"})";
    auto tc=[](std::string name, std::string v){ return "[TOOL_CALLS]"+name+"[ARGS]"+v; };
    const std::vector<fixture> tests={
        {"control",tc(c,simple),{{c,simple,{}}}},
        {"hyphen",tc(a,simple),{{a,simple,{}}}},
        {"nested","[THINK]check[/THINK]"+tc(b,val),{{b,val,{}}}},
        {"parallel",tc(a,simple)+tc(b,val),{{a,simple,{}},{b,val,{}}}},
        {"truncated",tc(b,R"({"formula":"x)"),{}},
        {"bad_escape",tc(b,R"({"formula":"a\q"})"),{}},
        {"missing",tc(b,R"({"meta":{"on":true}})"),{}},
        {"wrong_type",tc(b,R"({"formula":42})"),{}},
        {"empty",tc(b,"{}"),{}},
        {"unknown",tc("missing-name",simple),{}},
        {"duplicate",tc(b,R"({"formula":"x","formula":"y"})"),{}}
    };
    bool control=false;
    for (const auto & f : tests) {
        stats single,split,chars;
        trial(seed,f,{},single);
        for (size_t i=1;i<f.text.size();i++) trial(seed,f,{f.text.substr(0,i),f.text.substr(i)},split);
        std::vector<std::string> bytes;
        for (char ch : f.text) bytes.emplace_back(1,ch); // all fixture bytes are ASCII
        trial(seed,f,bytes,chars);
        report(f.label,"single",single);
        report(f.label,"splits",split);
        report(f.label,"bytes",chars);
        if (f.label=="control") control=single.parsed==1;
    }
    return control ? 0 : 4;
}
