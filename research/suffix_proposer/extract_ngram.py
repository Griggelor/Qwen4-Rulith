"""Extract only pinned MIT ngram-simple function for host comparison."""
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

COMMIT="a789d30647934854d4c35743a88fe3278cea4937"
REPO="rulith-dev/llama.cpp"
def get(path,sha):
    with urllib.request.urlopen(f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/{path}",timeout=45) as r:
        data=r.read(1024*1024+1)
    if len(data)>1024*1024 or hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()!=sha:
        raise ValueError("pinned blob drift: "+path)
    return data.decode("utf-8")
def main():
    lock=json.loads((Path(__file__).resolve().parents[2]/"source-lock.json").read_text())
    if lock["engine"]["commit"]!=COMMIT or lock["engine"]["url"]!="https://github.com/"+REPO+".git":
        raise ValueError("source lock drift")
    source=get("common/ngram-map.cpp","d1cb4519f2248d20772f917cea7c8578ddf89975")
    header=get("common/ngram-map.h","97608ef170f25783ba78347ebb63b50c4d2e638f")
    spec=get("common/speculative.cpp","b48abc0239bc4be548b4ab74fcdb2925c0249ac6")
    license_text=get("LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    if "*dp.result = common_ngram_simple_draft(config, *dp.prompt, dp.id_last);" not in spec:
        raise ValueError("caller drift")
    a=source.index("llama_tokens common_ngram_simple_draft(")
    b=source.index("// n-gram map",a)
    body=source[a:b].strip()
    if "match_pos = j;" not in body or "pattern.push_back(sampled);" not in body:
        raise ValueError("function drift")
    a=header.index("struct common_ngram_simple_config {")
    b=header.index("};",a)+2
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=False)
    (out/"upstream_simple.hpp").write_text(
        "/*\n"+license_text+"\n*/\n#pragma once\n#include <algorithm>\n#include <cstdint>\n#include <vector>\n"
        "using llama_token=int32_t;\nusing llama_tokens=std::vector<llama_token>;\n"
        "#define LOG_DBG(...) ((void)0)\n"+header[a:b]+"\n"+body+"\n#undef LOG_DBG\n")
    print("Q4R_NGRAM_SIMPLE_SOURCE PASS four pinned blobs")
if __name__=="__main__":main()
