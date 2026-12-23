"""Audit the independently downloaded artifact against separate build and input pins."""
import argparse
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'research/test63'))
from portable import closure,inventory,require,digest,PARENT_OUTER,PARENT_INNER,PARENT_NAME
import stage

def audit(archive,outer_sha,commit,engine,runtime,native):
    require(digest(archive.read_bytes())==outer_sha,'artifact digest')
    name='Qwen4-Rulith_Portable_gfx1151_Test63-Studio.zip'
    with ZipFile(archive) as outer:
        require(inventory(outer)=={name},'outer contents')
        raw=outer.read(name)
    with ZipFile(io.BytesIO(raw)) as z:
        names=inventory(z)
        manifest=json.loads(z.read('portable-manifest.json'))
        require(names==set(manifest['files'])|{'portable-manifest.json'},'inner contents')
        require(manifest['test_id']=='Test63' and manifest['build_id']==commit,'build')
        files={n:z.read(n) for n in manifest['files']}
        for n,b in files.items():
            require(dict(bytes=len(b),sha256=digest(b))==manifest['files'][n],n)
    require(digest(runtime.read_bytes())==PARENT_OUTER,'runtime digest')
    with ZipFile(runtime) as z:
        old=z.read(PARENT_NAME)
    require(digest(old)==PARENT_INNER,'parent package')
    changed={'hip/'+p for p in ('llama.dll','llama-common.dll','llama-server-impl.dll','mtmd.dll')}
    with ZipFile(io.BytesIO(old)) as z:
        require(set(files)==(inventory(z)-{'portable-manifest.json'})|
                {'licenses/test43-manifest.json','licenses/test63-source.json','licenses/LICENSE-onnxruntime'},'parent layout')
        for n in inventory(z)-changed-{'START_HIER.txt','portable-manifest.json'}:
            if n not in {'hip/ggml.dll','hip/ggml-base.dll','hip/ggml-cpu.dll','hip/ggml-hip.dll'}:
                require(files[n]==z.read(n),n)
        require(files['licenses/test43-manifest.json']==z.read('portable-manifest.json'),'parent provenance')
    from portable import DLLS
    ref=json.loads(native.read_bytes())
    require(set(ref)==DLLS,'wrong DLL set')
    for n in DLLS:
        b=files['hip/'+n]
        require(ref[n]==dict(bytes=len(b),sha256=digest(b)),'compiled image mismatch '+n)
        changed.add('hip/'+n)
    for marker in ('Q4R_NANO54_GDP','Q4R_NANO_PAIR54','Q4R_MTP_NORM54','Q4R_NANO_SPARSE54','Q4R_NANO_PRUNE54',
                   'Q4R_NANO_PREFILL54','STRIX_NANO_ROUTER_RANK54','Q4R_NANO_SCREEN54_SHADOW',
                   'Q4R_NANO_OVERLAP54','GLIM_WIDE44','Q4R_NANO_SPARSE44','Q4R_N5_DISPATCH'):
        require(marker.encode() in files['hip/ggml-hip.dll'],marker)
    meta=json.loads(files['licenses/test63-source.json'])
    lock=json.loads((root/'research/test44/source-lock.json').read_bytes())
    require(meta==json.loads((engine.parents[2]/'source63.json').read_bytes()),'complete source record')
    require(manifest['sources']['source']=='licenses/test63-source.json' and
            manifest['sources']['test43_inner_sha256']==PARENT_INNER and
            manifest['sources']['test43_outer_sha256']==PARENT_OUTER,'manifest source pins')
    require(meta['files']==stage.verify(engine) and meta['engine']==lock['engine'] and
            meta['distribution']==lock['distribution'],'source proof')
    for n in changed:
        require(b'TEST_ONLY_36' not in files[n] and b'TEST_ONLY_NANO45' not in files[n] and b'TEST_ONLY_56' not in files[n] and b'TEST56_TINY_DFLASH' not in files[n],n)
    require(b'Q4R_DEFER56' in files['hip/llama-common.dll'],'deferred row support')
    require(b'Q4R_MUSE57' in files['hip/llama-common.dll'],'Muse timing')
    require(b'Q4R_MASK57_VERBOSE' in files['hip/llama.dll'],'Nano graph sampling')
    require(b'Q4R_VISION57' in files['hip/mtmd.dll'],'singleton image encode')
    require(len(meta['delta57']) == 10 and 'src/unicode.cpp' in meta['delta57'],'Test57 source changes')
    require(len(meta['delta58'])==11 and 'tools/server/repeat58.h' in meta['delta58'] and
            'common/sampling.cpp' in meta['delta58'],'Test58 source changes')
    require(set(meta['delta59'])=={'src/llama-context.cpp','tools/server/memory59.h','tools/server/server-context.cpp','tools/server/server.cpp'},'Test59 source changes')
    expected60=['ggml/src/ggml-cuda/fattn.cu', 'ggml/src/ggml-cuda/mmq.cu', 'ggml/src/ggml-cuda/w1_60.h', 'src/models/nemochonk.cpp', 'src/prefill60.h', 'tools/server/muse60.h', 'tools/server/nano60.h', 'tools/server/policy45.h', 'tools/server/policy60.h', 'tools/server/q4r_test60.h', 'tools/server/realtime45.h', 'tools/server/server-common.cpp', 'tools/server/server-context.cpp', 'tools/server/server-context.h', 'tools/server/server-task.h', 'tools/server/server.cpp', 'tools/server/toolview60.h']
    require(meta['delta60']==expected60,'Test60 source changes')
    require(b'Q4R_NANO_PREFILL60' in files['hip/llama.dll'],'attention planner')
    require(all(x in files['hip/ggml-hip.dll'] for x in (b'Q4R_NANO_W1_60',b'Q4R_NANO60_TRACE')),'HIP switches')
    require(len(meta['files'])==153,'inventory length')
    server=files['hip/llama-server-impl.dll']
    require(meta['delta61']==['common/chat.cpp', 'common/chat.h', 'ggml/src/ggml-cuda/dsv4-hc.cu', 'src/models/nemochonk.cpp', 'tools/server/finalize61.h', 'tools/server/nano61.h', 'tools/server/realtime45.h', 'tools/server/repeat58.h', 'tools/server/server-context.cpp', 'tools/server/server-task.cpp', 'tools/server/server-task.h', 'tools/server/server.cpp', 'tools/server/toolcheck61.h'],'Test61 source changes')
    require(meta['delta62']==['common/speculative.cpp', 'ggml/src/ggml-cuda/bound62.h', 'ggml/src/ggml-cuda/fattn.cu', 'ggml/src/ggml-cuda/ggml-cuda.cu', 'ggml/src/ggml-cuda/top-k.cu', 'src/models/nemochonk.cpp', 'src/prefill62.h', 'tools/server/nano62.h', 'tools/server/server-common.cpp', 'tools/server/server-common.h', 'tools/server/server-context.cpp', 'tools/server/server.cpp'],'Test62 source changes')
    require(all(v in server for v in (b'Q4R_TEST62', b'Q4R_HTTP62', b'Q4R_NANO62', b'Q4R_IMAGE62')), 'server markers')
    require(b'Q4R_NANO_PREFILL62' in files['hip/llama.dll'], 'grouped prefill')
    require(b'Q4R_MTP62' in files['hip/llama-common.dll'], 'dense row path')
    require(all(v in files['hip/ggml-hip.dll'] for v in (b'Q4R_GPU62',b'Q4R_TOPK62',b'Q4R_NANO_PREFILL62')), 'HIP markers')
    require(meta['delta63']==['common/q4r_mix63.h', 'common/speculative.cpp', 'common/speculative.h', 'ggml/src/ggml-cuda/fattn.cu', 'ggml/src/ggml-cuda/ggml-cuda.cu', 'ggml/src/ggml-cuda/lightning-indexer.cu', 'src/llama-graph.cpp', 'src/models/nemochonk.cpp', 'tools/server/server-context.cpp', 'tools/server/server.cpp'],'Test63 source changes')
    for image,markers in {
        'llama-server-impl': ('Q4R_TEST63','Q4R_TRACE63','Q4R_MEMORY63','Q4R_ROUND63'),
        'llama-common': ('Q4R_MIX63','Q4R_NANO_MIX63'),
        'llama': ('Q4R_NANO_GATHER63','Q4R_NANO_INDEX63','Q4R_NANO_EXPERT63'),
        'ggml-hip': ('Q4R_EXPERT63','Q4R_INDEX63','Q4R_GATHER63','head_us','w1_us','w2_us')
    }.items():
        for marker in markers:
            require(marker.encode() in files['hip/'+image+'.dll'],image+' '+marker)
    if not __debug__: raise RuntimeError('assertions required')
    for image in ('hip/ggml-hip.dll','hip/llama.dll'):
        assert b'Q4R_HC_TRACE' in files[image],image
    for marker in (b'Q4R_NANO61',b'Q4R_TEST61',b'Q4R_TOOL61',b'Q4R_ROUTE61',b'invalid_tool_call'):
        assert marker in files['hip/llama-server-impl.dll'],marker
    assert b'Q4R_FIXTURE61_ONLY' not in files['hip/llama-server-impl.dll']
    for marker in (b'Q4R_TEST60',b'Q4R_FLASH60_TOTAL',b'Q4R_VISION60',b'Q4R_MUSE60',b'Q4R_NANO60_CHOICE',b'Q4R_TOOL60',b'Q4R_TEST60_RECOVER',b'Q4R_TEST59',b'Q4R_VRAM59',b'Q4R_ADMISSION59',b'Q4R_PLACEMENT59',b'Q4R_PRESSURE59',b'Q4R_TEST58',b'Q4R_GUARD58',b'Q4R_REPEAT58',b'Q4R_WIDTH58',b'Q4R_MUSE58',b'Q4R_MEMORY58',b'Q4R_POOL58'):
        require(marker in server,repr(marker))
    require(b'llama_q4r_weights59' in server and b'llama_q4r_weights59' in files['hip/llama.dll'],'placement check linkage')
    require(b'Q4R_HEAD59' in files['hip/llama.dll'],'head placement marker')
    require(b'TEST_ONLY_60' not in server,'test-only marker')
    require(b'TEST_ONLY_59' not in server,'test-only marker')
    require(b'TEST_ONLY_58' not in server,'test-only marker')
    for marker in (commit.encode(),b'Q4R_TEST57',b'Q4R_VISION57',b'Q4R_IMAGE57',b'Q4R_TEST56',b'Q4R_MODE56',b'Q4R_DUAL56',b'Q4R_MEMORY56',b'Q4R_TEST55',b'Q4R_MEDIA55',b'Q4R_REPLAY55',b'Q4R_TEST54',b'Q4R_PROFILE54',b'Q4R_TEST53',b'Q4R_PROFILE53',b'Q4R_BRANCH53',b'Q4R_TEST52',b'Q4R_DISK52',b'Q4R_BRANCH52',b'Q4R_DUAL52',b'Q4R_TEST49',b'Q4R_MATCH49',b'Q4R_TEST48',b'Q4R_CONTROL46',b'Q4R_DEPTH47',b'Q4R_PREFIX48',b'Q4R_TEST45',b'Q4R_REALTIME45',b'Q4R_DISTANCE45',b'Q4R_ROUTE45',
                   b'541f4d6ee230747a34d4a2c6890e6e08cc8b19c461226dc1829701a544e46e8a'):
        require(marker in server,repr(marker))
    for marker in (b'Q4R_NPU53_GRAPH',b'Q4R_NPU53_RECOVER',b'Q4R_NPU52_CALLBACK',b'OrtGetApiBase',b'Q4R_NANO_MASK49',b'Q4R_NANO_Q849',b'nano.mask49',b'nano.index54',b'nano.gather54'):
        require(marker in files['hip/llama.dll'],repr(marker))
    from sdk import HEADER, LICENSE
    require(meta['ort52_c_api_sha256']==HEADER and meta['ort52_license_sha256']==LICENSE and
            digest(files['licenses/LICENSE-onnxruntime'])==LICENSE,'ORT header or notice')
    require(b'cpu-control' not in files['hip/llama.dll'],'CPU control leaked')
    check=closure(files)
    require(check==manifest['checks']['pe'],'PE report')
    print(json.dumps(dict(package=name,bytes=len(raw),sha256=digest(raw),outer_bytes=archive.stat().st_size,
              outer_sha256=outer_sha,commit=commit,members=len(names),source_files=len(meta['files']),pe=check),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('archive','outer_sha','commit','engine','runtime','native'):
        p.add_argument(n,type=str if n in ('outer_sha','commit') else Path)
    audit(**vars(p.parse_args()))
