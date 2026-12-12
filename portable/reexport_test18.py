"""Re-export one exact already-qualified Test18 inner ZIP, not a new build.

Require pinned outer and inner bytes, single exact archive member, bounded
extraction, no overwriting, no extraction of arbitrary paths. No credentials.
"""
import argparse,hashlib,hmac,os,stat,zipfile
from pathlib import Path

NAME="Qwen4-Rulith_Portable_gfx1151_Test18.zip"
OUTER_SIZE=149582117
OUTER_SHA="4549a53d85957a10fe89d9352a59e0858df80f89db0a0fc5eadb3ad760ae060e"
INNER_SIZE=149581923
INNER_SHA="6097b0fed6ccd376e5c72ea202c939e9f6de6732fe5ca1e5dee0507a420f2005"
CHUNK=1024*1024

def digest(stream,limit,sink=None):
    total=0;h=hashlib.sha256()
    while True:
        b=stream.read(CHUNK)
        if not b:break
        total+=len(b)
        if total>limit:raise ValueError("archive exceeds pinned size")
        h.update(b)
        if sink is not None:sink.write(b)
    return total,h.hexdigest()

def verified_copy(source,out,*,outer_size=OUTER_SIZE,outer_sha=OUTER_SHA,inner_size=INNER_SIZE,inner_sha=INNER_SHA):
    if out.name!=NAME:raise ValueError("unexpected output name")
    with source.open("rb") as f:
        n,h=digest(f,outer_size)
        if n!=outer_size or not hmac.compare_digest(h,outer_sha):raise ValueError("outer archive identity mismatch")
        f.seek(0)
        with zipfile.ZipFile(f) as z:
            infos=z.infolist()
            if len(infos)!=1:raise ValueError("expected exactly one inner ZIP")
            item=infos[0]
            mode=(item.external_attr>>16)&0xffff
            if (item.filename!=NAME or item.is_dir() or item.file_size!=inner_size or item.flag_bits&1
                or stat.S_IFMT(mode) not in (0,stat.S_IFREG)):
                raise ValueError("unexpected inner archive member")
            # Open exclusive, remove only the output this invocation created
            # if verification fails. Same input descriptor throughout.
            created=False
            try:
                with out.open("xb") as dst:
                    created=True
                    with z.open(item) as src:n,h=digest(src,inner_size,dst)
                    if n!=inner_size or not hmac.compare_digest(h,inner_sha):raise ValueError("inner archive identity mismatch")
                f.seek(0)
                n,h=digest(f,outer_size)
                if n!=outer_size or not hmac.compare_digest(h,outer_sha):raise ValueError("source changed during copy")
            except BaseException:
                if created:out.unlink()
                raise
    print("Q4R_TEST18_IDENTICAL_REEXPORT bytes="+str(inner_size)+" sha256="+inner_sha+" PASS")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    verified_copy(a.source,a.out)
if __name__=="__main__":main()
