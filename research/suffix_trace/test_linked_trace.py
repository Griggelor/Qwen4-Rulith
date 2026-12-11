"""Synthetic exact linked API fixtures; no model or external token data."""
from pathlib import Path
import subprocess
import sys
import tempfile
from trace_replay import run,parse

def write(path,prefix,continuation,n=4,w=8):
    path.write_text("Q4R_SUFFIX_TRACE_V1\n"+f"{len(prefix)} {len(continuation)} {n} {w}\n"+
                    " ".join(map(str,prefix+continuation))+"\n",encoding="ascii")

def main(exe):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"trace.txt"
        rows=[]
        for kind,n in (("periodic",8192),("unique",8192),("periodic",200000),("frequent",200000)):
            f=(lambda i:i%11) if kind=="periodic" else ((lambda i:i) if kind=="unique" else
                (lambda i:0 if i%2 else i//2+1))
            tokens=[f(i) for i in range(n+64)]
            write(p,tokens[:n],tokens[n:])
            r=run(exe,p,"synthetic");a=r["aggregates"]
            if kind=="periodic":
                assert (a["cycles"],a["proposed"],a["matches"],a["full_cycles"],a["tail_cycles"],a["censored"])==(8,57,57,7,1,1),a
            else:
                assert (a["cycles"],a["proposed"],a["matches"],a["full_cycles"],a["tail_cycles"])==(64,0,0,56,8),a
            rows.append((a,r["routes"]))
        # Short history and finite tail with no draft.
        write(p,[1],[2,3],n=1,w=1)
        a=run(exe,p,"synthetic")["aggregates"]
        assert (a["cycles"],a["matches"],a["full_cycles"],a["tail_cycles"])==(2,0,1,1)
        prefix=b"Q4R_SUFFIX_TRACE_V1\n"
        bad=[b"bad\n1 1 4 8\n1 2\n",prefix+b"1 0 4 8\n1\n",
             prefix+b"262144 1 4 8\n1 2\n",prefix+b"1 1 0 8\n1 2\n",
             prefix+b"1 1 4 9\n1 2\n",prefix+b"1 1 4 8\n1\n",
             prefix+b"1 1 4 8\n1 2 3\n",prefix+b"1 1 4 8\n1 -2\n",
             prefix+b"1 1 4 8\n1 262144\n",prefix+b"1 1 4 8\n1 2x\n",
             prefix+b"1 1 4 8\n1 999999999999999999999\n",
             prefix+b"1 1 4 8\n1 2"+b" "*(4*1024*1024)]
        for raw in bad:
            p.write_bytes(raw)
            proc=subprocess.run([str(exe.resolve()),str(p)],capture_output=True,timeout=30)
            assert proc.returncode!=0 and b"Q4R_SUFFIX_TRACE_RESULT" not in proc.stdout
        # Independently mutate valid aggregate records.
        a,r=rows[0]
        def line(marker,d):
            return marker+" "+" ".join(f"{k}={v}" for k,v in d.items())
        good=line("Q4R_SUFFIX_TRACE_RESULT",a)+"\n"+line("Q4R_SUFFIX_HYBRID_ROUTES",r)
        expected=(a["prefix"],a["continuation"],a["ngram"],a["width"])
        assert parse(good,expected,"synthetic")["proposal_parity"]=="PASS"
        for text in (good+"\n"+good,good.replace("parity=1","parity=0"),
                     good.replace("physical_gpu=0","physical_gpu=1"),
                     good.replace("full_matches=56","full_matches=55"),
                     good.replace("tail_emitted=1","tail_emitted=2"),
                     good.replace("max_chain="+str(r["max_chain"]),"max_chain=129"),
                     good.replace("cycles=8","cycles=9",1),good.splitlines()[0]):
            try:parse(text,expected,"synthetic")
            except ValueError:pass
            else:raise AssertionError("invalid report accepted")
        # A promotion may fail during construction/synchronize, before a
        # single flat success. The fallback route remains valid.
        a,_=rows[1]
        failed=dict(recent=0,chain=0,flat=0,fallback=a["cycles"],promotions=1,disabled=1,max_chain=128)
        evidence=line("Q4R_SUFFIX_TRACE_RESULT",a)+"\n"+line("Q4R_SUFFIX_HYBRID_ROUTES",failed)
        expected=(a["prefix"],a["continuation"],a["ngram"],a["width"])
        assert parse(evidence,expected,"synthetic")["routes"]["disabled"]==1
        try:parse(evidence.replace("promotions=1","promotions=2"),expected,"synthetic")
        except ValueError:pass
        else:raise AssertionError("unaccounted promotion accepted")
        print("Q4R_SUFFIX_TRACE_FIXTURES PASS positive=5 negative_input=12 negative_report=9 fallback_report=1 synthetic=1 physical_gpu=NOT_RUN")

if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("expected linked trace executable")
    main(Path(sys.argv[1]))
