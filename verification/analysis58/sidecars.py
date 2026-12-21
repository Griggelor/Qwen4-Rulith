"""Probe the archived Windows launcher with both approved real DFlash2 files and synthetic target headers."""
from pathlib import Path
import os,subprocess,sys,tempfile,hashlib,urllib.request
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'portable'),str(root/'verification/test45')]
from profile_probe import gguf_fixture
from sidecars import pins,fields
if not __debug__: raise RuntimeError('assertions required')
exe=Path(sys.argv[1]).resolve()
env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','LLAMA_','STRIX_','GGML_'))}
env['Q4R_PERF_PROBE_ONLY']='1'
with tempfile.TemporaryDirectory(prefix='flash next ') as tmp:
    d=Path(tmp)
    target=gguf_fixture(d/'flash-00001-of-00002.gguf','flash',123)
    other=gguf_fixture(d/'mmproj-mtp.gguf','flash',15,1)
    gguf_fixture(d/'mtp-00002-of-00004.gguf','flash',15,1)
    def probe(mark,opts=(),bad=False):
        r=subprocess.run([exe,'-m',target,'-ngl','1','-np','1','--spec-draft-n-max','3',
                          '--spec-draft-n-min','0',*opts],env=env,cwd=d,capture_output=True,
                          text=True,errors='replace',timeout=90)
        log=r.stdout+r.stderr
        assert bool(r.returncode)==bad and mark in log,(r.returncode,mark,log[-1500:])
        if not bad: assert 'Q4R_TEST58 build=' in log
        print('PASS startup',mark,flush=True)
    probe('mtp_candidates=0 dflash_candidates=0 selected=none')
    stem='Qwen3.8-Flash-Next-DFlash2'
    for i,(owner,expected) in enumerate(pins.items()):
        draft=d/f'{owner} {stem}-Q8_0.gguf'
        h=hashlib.sha256()
        url=f'https://huggingface.co/{owner}/{stem}-GGUF/resolve/main/{stem}-Q8_0.gguf'
        with urllib.request.urlopen(url,timeout=120) as r,draft.open('xb') as f:
            while chunk:=r.read(1048576):
                f.write(chunk)
                if f.tell()>1024**3: raise ValueError('size')
                h.update(chunk)
        assert h.hexdigest()==expected
        with draft.open('rb') as f:
            m=fields(f.read(32*1048576))
            assert m['dflash.block_size']==8 and m['dflash.block_count']==5
            assert m['dflash.attention.sliding_window']==2048 and list(m['dflash.attention.sliding_window_pattern'])==[True]*5
            print('PASS bounded Flash SWA header',owner,flush=True)
        print('PASS real header',owner,flush=True)
        if i==0:
            probe('mtp_candidates=0 dflash_candidates=1 selected=dflash2',['--mmproj',other])
            probe('selected=dflash2',['--spec-type','ngram-mod'])
            mtp=gguf_fixture(d/'MTP ownhead.gguf','flash',15,1)
            probe('mtp_candidates=1 dflash_candidates=1 selected=mtp')
            pair=['-md',mtp,'--spec-type','draft-mtp','--spec-type','draft-dflash2','--spec-draft-model',draft]
            probe('approved_sidecar=1 dual=1',pair+['--temp','0.6'])
            probe('approved_sidecar=1 dual=1',pair+['--temp','0','--mmproj',other])
            probe('approved_sidecar=1 dual=1',pair+['--temp','0'])
            probe('approved_sidecar=1 dual=1',['-md',draft,'--spec-draft-model',mtp,'--spec-type','draft-dflash2,draft-mtp','--temp','0.6'])
            probe('Q4R_SPEC56 candidate=1 projector=1 sampled=1',['--temp','0.6','--mmproj',other])
            probe('approved_sidecar=1 dual=1',pair+['--temp','0.6','--mmproj',other])
            for veto in ('Q4R_TEST56','Q4R_DUAL56','Q4R_PROFILE','Q4R_MEDIA55'):
                env[veto]='0'
                probe('approved_sidecar=1 dual=0',pair+['--temp','0.6','--mmproj',other])
                del env[veto]
            for _ in range(5):
                probe('conflicting draft paths',['-md',draft,'--spec-draft-model',mtp,'--spec-type','draft-mtp'],True)
            mtp.unlink()
            first=draft
        else:
            probe('mtp_candidates=0 dflash_candidates=2 selected=none')
            first.unlink()
            probe('mtp_candidates=0 dflash_candidates=1 selected=dflash2')
            with draft.open('ab') as out: out.write(b'X')
            probe('mtp_candidates=0 dflash_candidates=0 selected=none')
