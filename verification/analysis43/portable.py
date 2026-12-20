"""Verify the download against Test42, a local independent stage and the CI digest."""
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import struct
import sys
import zipfile


def digest(b):
    return hashlib.sha256(b).hexdigest()


def read_outer(path, version, expected):
    path = Path(path)
    assert digest(path.read_bytes()) == expected, 'outer digest'
    name = f'Qwen4-Rulith_Portable_gfx1151_Test{version}-Studio.zip'
    with zipfile.ZipFile(path) as outer:
        assert outer.namelist() == [name]
        return outer.read(name)


def path_ok(name):
    p = PurePosixPath(name)
    return name and p.as_posix() == name and not p.is_absolute() and '..' not in p.parts and not set(':\\') & set(name)


def pe(data):
    """Read PE32+ imports and named exports from section-backed RVAs."""
    def number(pos, fmt='I'):
        return struct.unpack_from('<'+fmt, data, pos)[0]
    def string(pos):
        return data[pos:data.index(b'\0',pos)].decode('ascii')
    header = number(60)
    assert data[:2] == b'MZ' and data[header:header+4] == b'PE\0\0'
    opt = header+24
    assert number(header+4,'H') == 0x8664 and number(opt,'H') == 0x20b
    sections = opt + number(header+20,'H')
    spans = [struct.unpack_from('<IIII',data,sections+i*40+8) for i in range(number(header+6,'H'))]
    def offset(rva):
        for _,start,n,raw in spans:
            if start <= rva < start+n:
                return raw+rva-start
        raise ValueError('bad RVA')
    exports = set()
    imports = {}
    if number(opt+112):
        table = offset(number(opt+112))
        count = number(table+24)
        if count:
            names = offset(number(table+32))
            for i in range(count):
                exports.add(string(offset(number(names+4*i))))
    if number(opt+120):
        desc = offset(number(opt+120))
        while number(desc+12):
            dll = string(offset(number(desc+12))).lower()
            thunk = offset(number(desc) or number(desc+16))
            names = imports.setdefault(dll, [])
            while number(thunk,'Q'):
                value = number(thunk,'Q')
                names.append(None if value>>63 else string(offset(value)+2))
                thunk += 8
            desc += 20
    return imports, exports


def closure(z, checks):
    allowed = set(json.loads(z.read('licenses/original-runtime-contract.json'))['external_imports'])
    binaries = {p[4:].lower():pe(z.read(p)) for p in z.namelist()
                if p.startswith('hip/') and p.lower().endswith(('.dll','.exe'))}
    assert len(binaries) == 23 == checks['pe']['x64_pe_files']
    count = 0
    for name,(imports,_) in binaries.items():
        for dep, symbols in imports.items():
            if dep in binaries:
                assert set(symbols) <= binaries[dep][1], (name,dep,set(symbols)-binaries[dep][1])
                count += len(symbols)
            else:
                assert dep in allowed, (name,dep)
    assert count == checks['pe']['local_import_symbols_checked'], count
    return count


def main(export, parent, stage, expected, commit):
    before = read_outer(parent,42,'d05c9e7561c1c5224107b5c4faa69d235360b9809f1f869ee330fa59f78053ea')
    assert digest(before)=='06caf515ddcff0462db50e9590c449df1119a147190b5c7d177718462a2bdb3e'
    with zipfile.ZipFile(io.BytesIO(before)) as old:
        original = old.read('portable-manifest.json')
        previous = json.loads(original)['files']
        inventory = json.loads(old.read('licenses/test42-source.json'))['files']
    raw = read_outer(export,43,expected)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        manifest = json.loads(z.read('portable-manifest.json'))
        files = manifest['files']
        assert manifest['test_id']=='Test43' and manifest['experimental'] and manifest['package_commit']==commit
        assert manifest['sources']==dict(parent=digest(before),source='licenses/test43-source.json')
        assert len(set(p.lower() for p in z.namelist()))==len(z.namelist())
        assert set(z.namelist())==set(files)|{'portable-manifest.json'}
        assert set(files)==set(previous)|{'licenses/test42-manifest.json','licenses/test43-source.json'}
        assert z.read('licenses/test42-manifest.json')==original
        for p,r in files.items():
            assert path_ok(p) and not p.lower().startswith(('ds41','synthetic36'))
            data=z.read(p)
            assert len(data)==r['bytes'] and digest(data)==r['sha256'],p
        changed = {p for p in previous if files[p]['sha256']!=previous[p]['sha256']}
        required = {'START_HIER.txt','hip/llama-server-impl.dll','hip/llama.dll','hip/llama-common.dll'}
        assert required <= changed <= required|{'hip/mtmd.dll'},changed
        assert {p for p in files if p.startswith('.kpack/')}=={
            '.kpack/blas_lib_gfx1151.kpack','.kpack/solver_lib_gfx1151.kpack'}
        assert z.read('hip/q4r-profile.txt').strip()==b'auto-mtp'
        assert b'Test43' in z.read('START_HIER.txt')
        for stem,markers in {
            'llama':'Q4R_COPY43 Q4R_MEMORY43_HOST Q4R_PREFILL43 llama_copy43_outputs',
            'llama-common':'Q4R_PREFILL43_GATHER Q4R_PREFILL43_SYNC Q4R_MUSE35',
            'llama-server-impl':'Q4R_PAUSE43 Q4R_CACHE43 Q4R_HOST43 Q4R_COPY43 Q4R_FLASH_CHAT41 Q4R_COPY42',
            'ggml-hip':'Q4R_MUSE42_VERIFY_LAUNCH Q4R_MUSE40_PAIR_LAUNCH Q4R_GDP40'}.items():
            data=z.read('hip/'+stem+'.dll')
            assert b'TEST_ONLY_36' not in data
            for key in markers.split():
                assert key.encode() in data,key
        info=json.loads(z.read('licenses/test43-source.json'))
        sources=info['files']
        assert len(sources)==91 and len(inventory)==88
        assert info['project_commit']==commit
        assert set(info['test43_delta'])=={p for p in sources if sources[p]!=inventory.get(p)}=={
            'common/copy43.h','common/speculative.cpp','tools/server/server-context.cpp',
            'tools/server/host43.h','tools/server/pause43.h','src/llama-context.cpp','src/llama-ext.h'}
        assert set(inventory)<=set(sources)
        for p,r in sources.items():
            assert path_ok(p)
            data=(Path(stage)/p).read_bytes()
            assert len(data)==r['bytes'] and digest(data)==r['sha256'],p
        checks=manifest['checks']
        assert checks['hip_only_version_help']==checks['hostile_path']=='PASS'
        assert checks['gpu']==checks['studio']=='NOT_RUN'
        assert len(checks['profile_probe']['cases'])==50
        count=closure(z,checks)
        print(json.dumps(dict(commit=commit,outer=expected,outer_bytes=Path(export).stat().st_size,
              inner=digest(raw),inner_bytes=len(raw),entries=len(z.namelist()),changes=sorted(changed),
              source_records=len(sources),local_imports=count,launcher_cases=50)))


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=6:
        raise SystemExit('Pass Test43 outer ZIP, Test42 outer ZIP, Test43 source root, outer SHA-256, build commit')
    main(*sys.argv[1:])
