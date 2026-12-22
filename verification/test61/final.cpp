// Diagnostic for the Test61 candidate sources. No model, network or tool execution.
// Feed synthetic completions into the server's own chat session and delta encoder.
#include "server-task.h"
#include "server-chat.h"
#include <fstream>
#include <set>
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
void require61(bool ok, const char * reason) {
    if (!ok) throw std::runtime_error(reason);
}

void trial(const common_chat_session & seed, const fixture & f, const std::vector<std::string> & parts,
           stop_type code, bool valid, bool text=false) {
    task_result_state state(seed);
    for (const auto & part : parts) {
        std::vector<common_chat_msg_diff> diffs;
        state.update_chat_msg(common_chat_input(part),true,diffs);
        for (const auto & d : diffs) {
            require61(!server_chat_msg_diff_to_json_oaicompat(d).contains("tool_calls"),"early release");
        }
        require61(state.chat_msg.tool_calls.empty(),"partial actionable state");
    }
    server_task_result_cmpl_final out{};
    out.stream=!parts.empty();
    out.stop=code;
    if (parts.empty()) out.content=common_chat_input(f.text);
    out.update(state);
    const auto chat=out.stream?out.to_json_oaicompat_chat_stream():out.to_json_oaicompat_chat();
    const auto resp=out.stream?out.to_json_oaicompat_resp_stream():out.to_json_oaicompat_resp();
    const auto & envelope=out.stream?resp.back().at("data").at("response"):resp;
    if (!valid) {
        require61(out.error61 && state.chat_msg.tool_calls.empty() && out.oaicompat_msg_diffs.empty(),"invalid released");
        require61(chat.dump().find("invalid_tool_call")!=std::string::npos && chat.dump().find("\"tool_calls\"")==std::string::npos,"chat not rejected");
        require61(envelope.at("status")=="failed" && envelope.at("output").empty(),"Responses false success");
        require61(!out.stream || (resp.size()==1 && resp.back().at("event")=="response.failed"),"failure framing");
        return;
    }
    require61(!out.error61 && envelope.at("status")=="completed","rejected valid");
    const auto & tail=out.stream?chat.back():chat;
    require61(tail.at("choices").at(size_t(0)).at("finish_reason")== (text?"stop":"tool_calls"),"chat stop");
    calls parsed,wire,responses;
    std::set<std::string> ids;
    for (const auto & c : state.chat_msg.tool_calls) {
        require61(!c.id.empty() && ids.insert(c.id).second,"ids");
        parsed.push_back({c.name,c.arguments,{}});
    }
    for (const auto & item : envelope.at("output")) if (item.at("type")=="function_call") {
        require61(item.at("status")=="completed","function status");
        responses.push_back({item.at("name").get<std::string>(),item.at("arguments").get<std::string>(),{}});
    }
    for (const auto & d : out.oaicompat_msg_diffs) {
        const auto delta=server_chat_msg_diff_to_json_oaicompat(d);
        if (!delta.contains("tool_calls")) continue;
        const auto & t=delta.at("tool_calls").at(size_t(0));
        size_t i=t.at("index").get<size_t>();
        require61(i<8,"index");
        if (wire.size()<=i) wire.resize(i+1);
        const auto & fn=t.at("function");
        if (fn.contains("name")) {
            wire[i].name=fn.at("name").get<std::string>();
            wire[i].appended+=wire[i].name;
        }
        if (fn.contains("arguments")) wire[i].args+=fn.at("arguments").get<std::string>();
    }
    require61(matches(parsed,f.expected) && matches(wire,f.expected) && matches(wire,f.expected,true) &&
              matches(responses,f.expected),"changed call");
    if (out.stream) {
        size_t delta=0,done=0;
        for (const auto & e:resp) {
            delta += e.at("event")=="response.function_call_arguments.delta";
            done += e.at("event")=="response.function_call_arguments.done";
        }
        require61(delta==f.expected.size() && done==delta,"lost response events");
    }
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
    if (!seed.catalog61 || seed.grammar().empty()) return 6;
    size_t good=0,bad=0,interrupted=0;
    auto run=[&](const fixture & f) {
        size_t n=0;
        auto execute=[&](const std::vector<std::string> & chunks) {
            const bool valid=!f.expected.empty();
            trial(seed,f,chunks,STOP_TYPE_EOS,valid);
            trial(seed,f,chunks,STOP_TYPE_LIMIT,false);
            ++n; ++interrupted; if (valid) ++good; else ++bad;
        };
        std::cout << "BEGIN61 " << f.label << std::endl;
        execute({});
        for (size_t i=1;i<f.text.size();++i) execute({f.text.substr(0,i),f.text.substr(i)});
        std::vector<std::string> bytes;
        for (const char ch:f.text) bytes.emplace_back(1,ch);
        execute(bytes);
        std::cout << "PASS61 " << f.label << " n=" << n << std::endl;
    };
    for (const auto & f:tests) run(f);
    require61(good==475 && bad==429 && interrupted==904,"baseline counts");
    const std::string utf8=R"({"formula":")" "\xc3\xa4\xe2\x82\xac\xf0\x9f\x99\x82" R"(\n[TOOL_CALLS] } \"ok\""})";
    run({"utf8",tc(b,utf8),{{b,utf8,{}}}});
    run({"mixed",tc(a,simple)+tc(b,"{\"formula\":"),{}});
    run({"garbage",tc(b,simple)+"tail",{}});
    run({"duplicate_escape",tc(b,R"({"formula":"x","f\u006frmula":"y"})"),{}});
    run({"array",tc(b,"[]"),{}});
    run({"no_object",tc(b,""),{}});
    run({"broken_header","[TOOL_CALLS]x",{}});
    trial(seed,{"text","All done.",{}},{"All"," done."},STOP_TYPE_EOS,true,true);
    auto single=in;
    single.parallel_tool_calls=false;
    const common_chat_session limited(tmpls.get(),nullptr,single);
    trial(limited,tests[3],{},STOP_TYPE_EOS,false);
    auto duplicate=in;
    duplicate.tools.push_back(duplicate.tools.back());
    // Duplicate tools may also be rejected during grammar construction.
    bool rejected=false;
    try {
        common_chat_session dup(tmpls.get(),nullptr,duplicate);
        task_result_state state(dup);
        server_task_result_cmpl_final out{};
        out.stop=STOP_TYPE_EOS;
        out.content=common_chat_input(tests[0].text);
        out.update(state);
        rejected=out.error61 && state.chat_msg.tool_calls.empty();
    } catch (const std::exception &) { rejected=true; }
    require61(rejected,"ambiguous tool");
    std::cout << "PASS61 full good=" << good << " bad=" << bad << " limit=" << interrupted << std::endl;
    return 0;
}
