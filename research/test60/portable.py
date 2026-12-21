#!/usr/bin/env python3
"""Assemble an auditable Studio ZIP from a pinned Test43 and native export."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
PARENT_OUTER = 'a9e7e9953ef30db68b8cad51b49fb4c1b10f31908732d1b1c223e61da0ac6cbf'
PARENT_INNER = '948dbc9c6e8f5009603c3c4ef543fe2bf7962efa937385986b50a2d2a94ab336'
PARENT_NAME = 'Qwen4-Rulith_Portable_gfx1151_Test43-Studio.zip'
DLLS = {'ggml-base.dll', 'ggml-hip.dll', 'ggml.dll', 'ggml-cpu.dll', 'llama-common.dll',
        'llama-server-impl.dll', 'llama.dll', 'mtmd.dll'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory(z):
    names = z.namelist()
    require(len(names) == len(set(n.lower() for n in names)), 'duplicate or case-colliding ZIP member')
    for i in z.infolist():
        n = i.filename
        p = PurePosixPath(n)
        require(bool(n) and p.as_posix() == n and not p.is_absolute() and
                not {'..', '.'}.intersection(p.parts) and not any(c in n for c in ':\\') and
                not i.is_dir() and ((i.external_attr >> 16) & 0o170000) != 0o120000,
                'unsafe ZIP member: ' + n)
    return set(names)


def pe(data):
    """Return x64 PE imports and named and ordinal exports."""
    def number(pos, fmt='I'):
        return struct.unpack_from('<' + fmt, data, pos)[0]
    def string(pos):
        return data[pos:data.index(b'\0', pos)].decode('ascii')
    header = number(60)
    require(data[:2] == b'MZ' and data[header:header+4] == b'PE\0\0', 'invalid PE')
    opt = header + 24
    require(number(header+4, 'H') == 0x8664 and number(opt, 'H') == 0x20b, 'not x64 PE32+')
    sections = opt + number(header+20, 'H')
    spans = [struct.unpack_from('<IIII', data, sections+i*40+8) for i in range(number(header+6, 'H'))]
    def offset(rva):
        for _, start, size, raw in spans:
            if start <= rva < start + size:
                pos = raw + rva - start
                require(pos < len(data), 'RVA beyond file')
                return pos
        raise ValueError('unmapped RVA')
    exports, imports = set(), {}
    if number(opt+112):
        table = offset(number(opt+112))
        base, functions = number(table+16), number(table+20)
        if functions:
            addresses = offset(number(table+28))
            exports.update(base + i for i in range(functions) if number(addresses+4*i))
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
            while number(thunk, 'Q'):
                value = number(thunk, 'Q')
                names.append(value & 0xffff if value >> 63 else string(offset(value)+2))
                thunk += 8
            desc += 20
    return imports, exports


def closure(files):
    allowed = set(json.loads(files['licenses/original-runtime-contract.json'])['external_imports'])
    bins = {p[4:].lower(): pe(b) for p, b in files.items()
            if p.startswith('hip/') and p.lower().endswith(('.dll', '.exe'))}
    require(len(bins) == 23, 'unexpected PE count')
    count, external = 0, set()
    for name, (imports, _) in bins.items():
        for dep, symbols in imports.items():
            if dep in bins:
                missing = set(symbols) - bins[dep][1]
                require(not missing, f'{name}: missing exports from {dep}: {sorted(map(str, missing))}')
                count += len(symbols)
            else:
                require(dep in allowed, f'{name}: unexpected external dependency {dep}')
                external.add(dep)
    return dict(x64_pe_files=len(bins), local_import_symbols_checked=count,
                system_imports=sorted(external), dynamic_loads='NOT_FULLY_TESTED')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--version', required=True, choices=('60',))
    p.add_argument('--runtime-outer', required=True, type=Path)
    p.add_argument('--native-outer', required=True, type=Path)
    p.add_argument('--native-sha256', required=True, help='independently obtained full native artifact digest')
    p.add_argument('--build-id', required=True, help='40-character commit embedded in the native build')
    p.add_argument('--source-json', required=True, type=Path, help='independently staged source inventory')
    p.add_argument('--engine-root', type=Path, help='independently staged source tree; required for Test60')
    p.add_argument('--output', required=True, type=Path, help='new inner ZIP path; never overwrites')
    a = p.parse_args()
    require(re.fullmatch('[a-f0-9]{64}', a.native_sha256) is not None, 'invalid native SHA-256')
    require(re.fullmatch('[a-f0-9]{40}', a.build_id) is not None, 'invalid build ID')
    require(not a.output.exists(), 'output already exists')
    require(a.version != '60' or a.engine_root is not None, 'Test60 requires --engine-root')
    raw = a.runtime_outer.read_bytes()
    require(digest(raw) == PARENT_OUTER, 'Test43 outer SHA-256')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(inventory(z) == {PARENT_NAME}, 'Test43 outer contents')
        inner = z.read(PARENT_NAME)
    require(digest(inner) == PARENT_INNER, 'Test43 inner SHA-256')
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        names = inventory(z)
        parent_manifest = z.read('portable-manifest.json')
        manifest = json.loads(parent_manifest)
        records = manifest['files']
        require(manifest['test_id'] == 'Test43' and names == set(records) | {'portable-manifest.json'}, 'Test43 manifest')
        files = {n: z.read(n) for n in records}
        for n, b in files.items():
            require(records[n]['bytes'] == len(b) and records[n]['sha256'] == digest(b), 'Test43 payload mismatch: ' + n)
    require({n for n in files if n.startswith('.kpack/')} ==
            {'.kpack/blas_lib_gfx1151.kpack', '.kpack/solver_lib_gfx1151.kpack'}, 'kernel packs')
    require(not any(n.lower().startswith(('ds41/', 'synthetic36/')) for n in files), 'unwanted engine')
    native = a.native_outer.read_bytes()
    require(digest(native) == a.native_sha256, 'native SHA-256')
    source_name = 'source' + a.version + '.json'
    with zipfile.ZipFile(io.BytesIO(native)) as z:
        require(inventory(z) == DLLS | {'llama-server.exe', source_name}, 'native contents')
        source = z.read(source_name)
        require(source == a.source_json.read_bytes(), 'native and independently staged source inventories differ')
        info = json.loads(source)
        expected = json.loads((ROOT / ('research/test' + a.version) / 'expected.json').read_bytes())
        lock = json.loads((ROOT / 'research/test44/source-lock.json').read_bytes())
        require(info['files'] == expected and info['engine'] == lock['engine'] and
                info['distribution'] == lock['distribution'], 'source inventory or upstream pins differ')
        require(info['gpu'] == info['studio'] == 'NOT_RUN', 'unexpected source evidence')
        if a.engine_root is not None:
            root = a.engine_root.resolve()
            for name, rec in expected.items():
                path = root / name
                require(path.resolve().is_relative_to(root) and path.is_file() and not path.is_symlink(), 'unsafe source: ' + name)
                b = path.read_bytes()
                require(rec == dict(bytes=len(b), sha256=digest(b)), 'staged source mismatch: ' + name)
            for upstream, packaged in [('LICENSE', 'LICENSE-llama.cpp'),
                                        ('licenses/LICENSE-hipfire-APACHE', 'LICENSE-hipfire-APACHE'),
                                        ('licenses/NOTICE-hipfire', 'NOTICE-hipfire')]:
                require((root / upstream).read_bytes() == files['licenses/' + packaged], 'upstream license differs: ' + upstream)
        data = {n: z.read(n) for n in DLLS}
        pe(z.read('llama-server.exe'))
    impl = data['llama-server-impl.dll']
    require(('Q4R_TEST' + a.version).encode() in impl and a.build_id.encode() in impl, 'native build marker or build ID')
    require(all(b'TEST_ONLY_36' not in b and b'TEST_ONLY_56' not in b and b'SYNTHETIC_FRAME' not in b for b in data.values()), 'test-only marker')
    for n, b in data.items():
        files['hip/' + n] = b
    import sdk
    sdk.verify(a.source_json.resolve().parent)
    files['licenses/LICENSE-onnxruntime'] = Path(__file__).with_name('LICENSE-onnxruntime').read_bytes().replace(b'\r\n',b'\n')
    require(b'OrtGetApiBase' in data['llama.dll'] and b'Q4R_NPU52_CALLBACK' in data['llama.dll'], 'ORT bridge missing')
    require(b'Q4R_NPU53_GRAPH' in data['llama.dll'] and b'Q4R_NPU53_RECOVER' in data['llama.dll'] and
            b'cpu-control' not in data['llama.dll'] and b'cpu-fault' not in data['llama.dll'], 'NPU53 or test controls')
    files['licenses/test43-manifest.json'] = parent_manifest
    files['licenses/test' + a.version + '-source.json'] = source
    files['START_HIER.txt'] = (f'Qwen4-Rulith Test{a.version} experimental Studio package\r\n'
        'Extract into a new folder. Select the hip folder in Unsloth Studio; keep .kpack beside hip.\r\n'
        'GPU, real models and Studio have not been qualified by this packaging step.\r\n').encode()
    pe_report = closure(files)
    result = dict(test_id='Test' + a.version, experimental=True, build_id=a.build_id,
                  sources={'test43_outer_sha256': PARENT_OUTER, 'test43_inner_sha256': PARENT_INNER,
                           'native_sha256': a.native_sha256, 'source': 'licenses/test' + a.version + '-source.json'},
                  checks={'pe': pe_report, 'source_inventory': 'PASS', 'staged_source_and_engine_licenses': 'PASS' if a.engine_root else 'NOT_RUN', 'gpu': 'NOT_RUN',
                          'studio': 'NOT_RUN', 'real_models': 'NOT_RUN', 'windows_smoke': 'NOT_RUN'},
                  files={n: dict(bytes=len(b), sha256=digest(b)) for n, b in sorted(files.items())})
    files['portable-manifest.json'] = (json.dumps(result, indent=2, sort_keys=True) + '\n').encode()
    created = False
    try:
        f = a.output.open('xb')
        created = True
        with f, zipfile.ZipFile(f, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for n, b in sorted(files.items()):
                z.writestr(n, b)
        with zipfile.ZipFile(a.output) as z:
            require(inventory(z) == set(files), 'output inventory')
            for n, b in files.items():
                require(digest(z.read(n)) == digest(b), 'output readback: ' + n)
    except BaseException:
        if created:
            a.output.unlink(missing_ok=True)
        raise
    print(json.dumps(dict(output=str(a.output), bytes=a.output.stat().st_size,
                          sha256=digest(a.output.read_bytes()), pe=pe_report), indent=2))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, zipfile.BadZipFile, struct.error) as e:
        sys.exit('FAIL: ' + str(e))
