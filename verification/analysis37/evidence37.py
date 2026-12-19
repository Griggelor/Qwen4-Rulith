"""Read one single-slot process. Only known enums, counts and timings may leave it."""
from pathlib import Path
import importlib.util
import json
import re
import sys

# Load a private copy to extend source names without changing historical analysis.
path=Path(__file__).resolve().parents[1]/"analysis36"/"evidence36.py"
spec=importlib.util.spec_from_file_location("test37_accounting",path)
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.SOURCES+=("lexicon","phrase")
MARK=re.compile(r"\b(Q4R_MUSE_PACK37|Q4R_MUSE_ANCHOR37|Q4R_CHAT37|Q4R_REQUEST)\b")
CHAT="lex phrase shadow lex_search lex_match lex_verified lex_draft lex_keep phrase_search phrase_match phrase_verified phrase_draft phrase_keep repairs search_us updates collisions skipped"


def analyze(lines):
    admission=chat=None
    reads,anchors,fallbacks={},{},{}
    bad=0
    events=[]
    def stream():
        nonlocal admission,chat,bad
        for line in lines:
            m=MARK.search(line)
            if m:
                name=m.group()
                raw=dict(base.PAIR.findall(line[m.end():]))
                try:
                    if name=="Q4R_REQUEST":
                        events.append(chat)
                        chat=None
                    elif name=="Q4R_CHAT37":
                        if chat is not None: raise ValueError
                        chat=base.fields(raw,CHAT)
                        if max(chat[k] for k in ("lex","phrase","shadow"))>1: raise ValueError
                        for kind in ("lex","phrase"):
                            searches,matches,verified,draft,keep=(chat[kind+"_"+k] for k in ("search","match","verified","draft","keep"))
                            if not (searches>=matches>=verified and keep<=draft and verified<=draft<=verified*(3 if kind=="lex" else 2)):
                                raise ValueError
                            if (not chat[kind] and searches) or (chat["shadow"] and verified):
                                raise ValueError
                    elif name=="Q4R_MUSE_PACK37" and "enabled" in raw:
                        a=base.fields(raw,"admitted enabled")
                        if a["admitted"]!=1 or a["enabled"]>1 or admission is not None:
                            raise ValueError
                        admission=a
                    elif name=="Q4R_MUSE_PACK37":
                        t=base.fields(raw,"active rows width padded transfers")
                        if not (t["active"]==t["transfers"]==1 and 2<=t["rows"]<=16 and 0<t["width"]<t["padded"]
                                and admission and admission["enabled"]):
                            raise ValueError
                        t["read_bytes"]=4*t["rows"]*t["width"]
                        t["padded_bytes"]=4*t["rows"]*t["padded"]
                        if reads and any(t[k]!=next(iter(reads.values()))[k] for k in ("width","padded")):
                            raise ValueError
                        reads[t["rows"]]=t
                    elif name=="Q4R_MUSE_ANCHOR37" and raw.get("skipped")=="0":
                        a=base.fields(raw,"skipped rows outputs samplers embeddings sequences contiguous")
                        if not (2<=a["rows"]<=16 and a["embeddings"]<=1 and a["contiguous"]<=1):
                            raise ValueError
                        fallbacks[a["rows"]]=a
                    elif name=="Q4R_MUSE_ANCHOR37":
                        a=base.fields(raw,"skipped rows projected")
                        if not (a["skipped"]==1 and 2<=a["rows"]<=16 and a["projected"]==a["rows"]-1):
                            raise ValueError
                        anchors[a["rows"]]=a
                except (KeyError,ValueError):
                    bad+=1
            yield line
    summary=base.analyze(stream())
    def widths(table):
        return [table[k] for k in sorted(table)]
    summary["config"].update(pack37=admission,transfer37=reads.get(max(reads,default=0)),
                             anchor37=anchors.get(max(anchors,default=0)),
                             transfers_by_width37=widths(reads),anchor_by_width37=widths(anchors),
                             anchor_fallbacks37=widths(fallbacks))
    summary["incomplete"]|=chat is not None
    if len(events)!=len(summary["requests"]): bad+=1
    for r,event in zip(summary["requests"],events):
        r["chat37"]=event
        for kind,src in (("lex","lexicon"),("phrase","phrase")):
            bins=[v for v in r["rounds"] if v["source"]==src]
            if bins and event is None:
                bad+=1
            if event and any(sum(v[key] for v in bins)!=event[kind+"_"+suffix]
                        for key,suffix in (("rounds","verified"),("offered","draft"),("kept","keep"))):
                bad+=1
    summary["malformed"]+=bad
    for r in summary["requests"]:
        if summary["malformed"]:
            r["muse_draft_observed"]=False
        r["chat_draft_observed"]=bool(summary["status"]=="completed" and not summary["malformed"] and
                r["accounting"]=="balanced" and r.get("chat37") and
                (r["chat37"]["lex_verified"] or r["chat37"]["phrase_verified"]))
    return summary


if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("Pass one single-slot process log")
    try:
        with Path(sys.argv[1]).open(encoding="utf-8",errors="replace") as f:
            print(json.dumps(analyze(f),indent=2))
    except OSError:
        raise SystemExit("Log unreadable")
