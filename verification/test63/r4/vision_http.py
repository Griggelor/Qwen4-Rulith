"""Experimental CPU integration fixture: artificial Nano + tiny Pixtral + PNG.

Runs the packaged Windows server, with no external model or image. A separate
poisoned projector exercises the predecode rejection and subsequent text
recovery. This is a functional CPU test, not model quality or GPU evidence.
"""
import base64
import json
import math
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'test44'))
import nano


def projector(path, bad=False, edge=16):
    # Shapes are GGML order. One small attention block, F32 throughout.
    meta = [
        ('general.name', 8, 'synthetic Pixtral test'),
        ('clip.projector_type', 8, 'pixtral'),
        ('clip.has_vision_encoder', 7, True),
        ('clip.use_silu', 7, True),
        ('clip.vision.embedding_length', 4, 32),
        ('clip.vision.feed_forward_length', 4, 64),
        ('clip.vision.block_count', 4, 1),
        ('clip.vision.projection_dim', 4, 128),
        ('clip.vision.attention.head_count', 4, 2),
        ('clip.vision.attention.layer_norm_epsilon', 6, 1e-5),
        ('clip.vision.image_size', 4, edge),
        ('clip.vision.preproc_image_size', 4, edge),
        ('clip.vision.spatial_merge_size', 4, 2),
        ('clip.vision.patch_size', 4, 8),
        ('clip.vision.image_mean', 6, [0.5, 0.5, 0.5]),
        ('clip.vision.image_std', 6, [0.5, 0.5, 0.5]),
    ]
    tensors = {
        'v.patch_embd.weight': (8, 8, 3, 32),
        'v.norm_embd.weight': (32,),
        'v.blk.0.ln1.weight': (32,),
        'v.blk.0.ln2.weight': (32,),
        'v.blk.0.attn_q.weight': (32, 32),
        'v.blk.0.attn_k.weight': (32, 32),
        'v.blk.0.attn_v.weight': (32, 32),
        'v.blk.0.attn_out.weight': (32, 32),
        'v.blk.0.ffn_gate.weight': (32, 64),
        'v.blk.0.ffn_up.weight': (32, 64),
        'v.blk.0.ffn_down.weight': (64, 32),
        'mm.patch_merger.weight': (128, 32),
        'mm.input_norm.weight': (32,),
        'mm.1.weight': (32, 64),
        'mm.2.weight': (64, 128),
        'v.token_embd.img_break': (128,),
    }
    desc, payload = bytearray(), bytearray()
    for name, dims in tensors.items():
        payload.extend(bytes(-len(payload) % 32))
        desc += nano.string(name) + struct.pack('<I', len(dims))
        desc += b''.join(nano.u64(d) for d in dims)
        desc += struct.pack('<I', 0) + nano.u64(len(payload))
        count = math.prod(dims)
        if bad and name == 'mm.2.weight':
            value = struct.pack('<I', 0x7fc00000)
        elif name.endswith('norm_embd.weight') or '.ln' in name:
            value = struct.pack('<f', 1.0)
        else:
            value = struct.pack('<f', 0.01)
        payload += value * count
    header = b'GGUF' + struct.pack('<I', 3) + nano.u64(len(tensors)) + nano.u64(len(meta))
    header += b''.join(nano.kv(k, typ, val) for k, typ, val in meta) + desc
    path.write_bytes(header + bytes(-len(header) % 32) + payload)


def png(width=16,height=16):
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))
    # A generated RGB gradient; stb_image decodes the real PNG payload.
    rows = b''.join(b'\0' + b''.join(bytes((x % 256, y % 256, 127)) for x in range(width)) for y in range(height))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def trial(exe, root, bad, auto=False, width=64, height=48):
    model, mmproj = root / 'nano.gguf', root / 'mmproj.gguf'
    nano.generate(model)
    header=model.read_bytes()
    old=nano.kv('nemochonk.context_length',4,512)
    assert header.count(old)==1
    model.write_bytes(header.replace(old,nano.kv('nemochonk.context_length',4,2048)))
    projector(mmproj, bad, width)
    # Media parts are converted to markers by the server before rendering.
    template = root / 'chat.jinja'
    template.write_text("{% for m in messages %}{% if m.content is string %}{{ m.content }}{% else %}{% for p in m.content %}{{ p.text }}{% endfor %}{% endif %}{% endfor %}", encoding='utf-8')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = 'http://127.0.0.1:' + str(port)
    env = {k: v for k, v in os.environ.items() if not k.startswith(('LLAMA_', 'GGML_', 'Q4R_', 'STRIX_', 'HIP_', 'NEMO_', 'GH_TOKEN', 'GITHUB_TOKEN'))}
    env.update(PATH=str(exe.parent) + os.pathsep + env.get('PATH', ''), Q4R_TEST34_SMALL='1', Q4R_TRACE63='1')
    cmd = [str(exe), '-m', str(model), '--mmproj', str(mmproj), '--no-mmproj-offload',
           '--port', str(port), '--host', '127.0.0.1', '--device', 'none', '-ngl', '0',
           '-c', '2048', '-np', '1', '-b', '1024', '-ub', '1024', '--no-warmup', '--fit', 'off',
           '--flash-attn', 'on', '--threads', '2', '--load-mode', 'none', '--spec-type', 'draft-mtp',
           '--jinja', '--chat-template-file', str(template)]
    # The Windows runner has no GPU. With offload requested, CLIP selects
    # CPU internally. This exercises the real context reload and retry logic.
    if auto:
        cmd.remove('--no-mmproj-offload')
        i=cmd.index('--device')
        cmd[i:i+2]=['--mmproj-offload']
        env['Q4R_VISION_AB63R4']='1'
    else:
        env['Q4R_VISION_FA63R4']='0'
        env['Q4R_VISION_OPS63R4']='1'
    image = 'data:image/png;base64,' + base64.b64encode(png(width,height)).decode('ascii')
    def request(with_image):
        content = [{'type': 'text', 'text': 'abc'}]
        if with_image:
            content.append({'type': 'image_url', 'image_url': {'url': image}})
            content.append({'type':'text','text':'def'})
        body = {'messages': [{'role': 'user', 'content': content}], 'max_tokens': 1,
                'temperature': 0, 'cache_prompt': False}
        req = Request(url + '/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'})
        try:
            with urlopen(req, timeout=60) as res:
                return res.status, res.read()
        except HTTPError as exc:
            return exc.code, exc.read()
    passed = False
    with (root / 'server.log').open('w+b') as out:
        process = subprocess.Popen(cmd, cwd=root, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            for _ in range(160):
                if process.poll() is not None:
                    raise RuntimeError('server exited during startup')
                try:
                    with urlopen(url + '/health', timeout=2) as res:
                        if res.status == 200:
                            break
                except OSError:
                    pass
                time.sleep(.25)
            else:
                raise RuntimeError('health timeout')
            code, raw = request(False)
            assert code == 200, (code, raw[:500])
            expected = json.loads(raw)['choices'][0]['message']['content']
            code, raw = request(True)
            if bad:
                assert code == 500 and b'Nano image projection failed' in raw, (code, raw[:500])
            else:
                assert code == 200, (code, raw[:500])
                assert json.loads(raw)['choices'], raw[:500]
            code, raw = request(False)
            assert code == 200, (code, raw[:500])
            assert json.loads(raw)['choices'][0]['message']['content'] == expected
            passed = True
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=30)
            out.seek(0)
            log = out.read().decode(errors='replace')
            if not passed:
                print(log[-6000:], flush=True)
            for line in log.splitlines():
                if any(marker in line for marker in ('Q4R_VISION63R4', 'Q4R_CTX63R3', 'GGML_ASSERT', 'Q4R_IMAGE57', 'Q4R_CARRY63R3', 'Q4R_END55', 'Q4R_CACHE63R3', 'CLIP using ')):
                    print(line, flush=True)
    expected_route = 'gpu' if auto else 'cpu'
    vision = [line for line in log.splitlines() if 'Q4R_VISION63R4 stage=predecode route='+expected_route+' ' in line]
    print('R4_HTTP_CASE',bad,auto,width,height,flush=True)
    # CLIP's informational output may be suppressed by the binary.
    # Check the server's actual device inventory in addition to the request.
    assert 'stage=config gpu_requested='+str(int(auto)) in log
    assert all('CLIP using CPU backend' in line for line in log.splitlines() if 'CLIP using ' in line)
    if auto:
        assert 'stage=load route=cpu_retry fa=off ok=1' in log
        if bad:
            assert 'stage=retry chunks=1 ok=0 sticky=0' in log
        else:
            assert 'stage=compare_end chunks=1 ok=1 sticky=0' in log
    else:
        assert 'stage=load route=cpu_retry' not in log
        assert 'stage=op op=im2col' in log
    if bad:
        assert 'before_target=1' in log and 'Q4R_IMAGE57 phase=decode' not in log
        assert 'buffers_cleared=1' in log and 'Q4R_END55 gen=0 ' in log
    else:
        rows=(width//16+1)*(height//16)-1
        assert f'Q4R_IMAGE57 phase=decode rows={rows} ' in log
        assert 'Q4R_CARRY63R3 phase=image' in log and 'equal=0' not in log
    assert len(vision) == 1 and ('ok=0' if bad else 'ok=1') in vision[0], vision
    assert 'GGML_ASSERT' not in log
    assert any('media_parts=1' in line and 'media_files=1' in line for line in log.splitlines() if 'Q4R_CTX63R3' in line)
    print('R4_VISION_CPU_PASS poison=' + str(int(bad)), flush=True)


if __name__ == '__main__':
    exe = Path('Complete/hip/llama-server.exe').resolve()
    assert exe.is_file(), exe
    devices=subprocess.run([exe,'--list-devices'],cwd=exe.parent,stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT,timeout=30,text=True,errors='replace')
    print(devices.stdout[-1500:],flush=True)
    assert devices.returncode==0 and 'Available devices:' in devices.stdout and '(none)' in devices.stdout
    errors=[]
    for case in [(False,False,512,416),(True,False,64,48),(False,True,464,272),(True,True,64,48)]:
        with tempfile.TemporaryDirectory() as d:
            try:
                trial(exe, Path(d), *case)
            except Exception as exc:
                import traceback
                traceback.print_exc()
                errors.append(case)
    if errors:
        raise AssertionError(errors)
