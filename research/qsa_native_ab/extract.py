"""Extract the exact original native expansion kernel for a direct A/B reference."""
import argparse,hashlib,json,urllib.request
from pathlib import Path
COMMIT="a789d30647934854d4c35743a88fe3278cea4937"
BLOB="2a2657007404eec80f91f2811b4d0564c3f57a04"
PATH="ggml/src/ggml-cuda/expand.cu"
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    lock=json.loads((Path(__file__).resolve().parents[2]/"source-lock.json").read_text())
    if lock["engine"]["commit"]!=COMMIT or lock["engine"]["url"]!="https://github.com/rulith-dev/llama.cpp.git":raise ValueError("source lock")
    with urllib.request.urlopen(f"https://raw.githubusercontent.com/rulith-dev/llama.cpp/{COMMIT}/{PATH}",timeout=45) as r:data=r.read(65537)
    if len(data)>65536 or hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()!=BLOB:raise ValueError("source blob drift")
    s=data.decode("utf-8");left="struct expand_layout {";right="static auto * counts ="
    if s.count(left)!=1 or s.count(right)!=1:raise ValueError("source anchors")
    start=s.index(left);end=s.index(right)
    code=s[start:end]
    if start>=end or "qsa_expand_complete_blocks_512(" not in code or "cast_cells" not in code:raise ValueError("source range")
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:f.write(code)
    print("Q4R_QSA_NATIVE_BASELINE_SOURCE",BLOB,"PASS")
if __name__=="__main__":main()
