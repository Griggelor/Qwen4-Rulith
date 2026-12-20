"""Use an isolated directory and sparse files to force eviction without allocating 4 GiB."""
import os,subprocess,sys,tempfile
from pathlib import Path
src=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    f=root/'model'; f.write_bytes(b'AAAA')
    exe=root/'harness'
    obj=root/'sha.o'
    cache=root/'store'; cache.mkdir()
    subprocess.run(['gcc','-O1','-I'+str(src/'vendor/hash'),'-c',src/'vendor/hash/sha256/sha256.c','-o',obj],check=True)
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=undefined',
                    '-I'+str(src),Path(__file__).with_suffix('.cpp'),obj,'-o',exe,'-ldl'],check=True)
    def expect(act,want):
        run=subprocess.run([exe,cache,f],input=act,text=True,capture_output=True,check=True)
        if run.stdout.strip()!=want or run.stderr: raise RuntimeError((act,want,run.stdout,run.stderr))
    expect('s','save'); expect('r','hit')
    item,=cache.glob('*.bin')
    expect('c','miss'); expect('p','miss')
    f.write_bytes(b'BBBB'); expect('r','miss')
    f.write_bytes(b'AAAA'); expect('r','hit')
    raw=item.read_bytes()
    item.write_bytes(raw[:-1]); expect('r','miss')
    item.write_bytes(raw[:-1]+bytes([raw[-1]^1])); expect('r','miss')
    item.write_bytes(raw); expect('r','hit')
    # A kill before rename must not publish incomplete bytes.
    item.unlink()
    partial=cache/'q4r52-tmp-1234567'
    partial.write_bytes(raw[:9]); expect('r','miss')
    sentinel=cache/('q4r52-'+'z'*64+'.bin')
    sentinel.write_bytes(b'unrelated')
    fake=[]
    for i in range(4):
        path=cache/f'q4r52-{i:064x}.bin'
        with path.open('wb') as out: out.truncate(1024**3)
        os.utime(path,(12345+i,12345+i))
        fake.append(path)
    expect('s','save')
    assert not fake[0].exists() and all(p.exists() for p in fake[1:])
    assert sentinel.read_bytes()==b'unrelated'
    expect('r','hit')
    item.unlink()
    expect('s','save'); expect('r','hit')
    print('PASS disk store: lock, restart, input/config/model misses, corruption, interruption, eviction, rebuild')
