"""Nine images, an independent tenth image and text recovery on the server under test."""
import sys
import base64, json, os, re, socket, struct, subprocess, tempfile, time, zlib
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request,urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"r5"))
from overflow_http import finite_model, spot, nano

def dark(w,h,gray):
    def chunk(tag, buf):
        return struct.pack('>I',len(buf))+tag+buf+struct.pack('>I',zlib.crc32(tag+buf))
    raw=(b'\0'+bytes([gray])*w*3)*h
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+
            chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))

def trial(exe, root):
    model, mmproj = root / 'nano.gguf', root / 'mmproj.gguf'
    nano.generate(model)
    header=model.read_bytes()
    old=nano.kv('nemochonk.context_length',4,512)
    assert header.count(old)==1
    model.write_bytes(header.replace(old,nano.kv('nemochonk.context_length',4,8192)))
    finite_model(mmproj,True,512,12)
    # Media parts are converted to markers by the server before rendering.
    template = root / 'chat.jinja'
    template.write_text("{% for m in messages %}{% if m.content is string %}{{ m.content }}{% else %}{% for p in m.content %}{{ p.text }}{% endfor %}{% endif %}{% endfor %}", encoding='utf-8')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = 'http://127.0.0.1:' + str(port)
    env = {k: v for k, v in os.environ.items() if not k.startswith(('LLAMA_', 'GGML_', 'Q4R_', 'STRIX_', 'HIP_', 'NEMO_', 'GH_TOKEN', 'GITHUB_TOKEN'))}
    env.update(PATH=str(exe.parent) + os.pathsep + env.get('PATH', ''), Q4R_TEST34_SMALL='1', Q4R_TRACE63='1', Q4R_SPLIT_WIDTH63R6='1')
    cmd = [str(exe), '-m', str(model), '--mmproj', str(mmproj), '--no-mmproj-offload',
           '--port', str(port), '--host', '127.0.0.1', '--device', 'none', '-ngl', '0',
           '-c', '8192', '-np', '1', '-b', '2048', '-ub', '2048', '--no-warmup', '--fit', 'off',
           '--flash-attn', 'on', '--threads', '2', '--load-mode', 'none', '--spec-type', 'draft-mtp',
           '--jinja', '--chat-template-file', str(template)]
    env['Q4R_VISION_FA63R4']='0'
    images=[dark(512,416,k) for k in (3,17)]
    images += [spot(512,416,k) for k in (449,3,121,522,700)]
    images += [spot(464,272,k) for k in (42,231)]
    def request(with_image):
        content = [{'type': 'text', 'text': 'abc'}]
        if with_image:
            for image in (images if with_image==1 else [spot(352,64,3)]):
                url_data='data:image/png;base64,'+base64.b64encode(image).decode('ascii')
                content.append({'type':'image_url','image_url':{'url':url_data}})
                content.append({'type':'text','text':'def'})
        body = {'messages': [{'role': 'user', 'content': content}], 'max_tokens': 6,
                'temperature': 0, 'cache_prompt': False}
        req = Request(url + '/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'})
        try:
            with urlopen(req, timeout=180) as res:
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
            assert code == 200 and json.loads(raw)['choices'], raw[:500]
            code, raw = request(2)
            assert code == 200 and json.loads(raw)['choices'], raw[:500]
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
                if any(marker in line for marker in ('Q4R_VISION63R4', 'Q4R_CTX63R3', 'GGML_ASSERT', 'Q4R_IMAGE57', 'Q4R_CARRY63R3', 'Q4R_END55', 'Q4R_CACHE63R3', 'Q4R_PIXTRAL63R5')):
                    print(line, flush=True)
    assert 'media_parts=9 media_files=9' in log
    assert 'media_entries=7017 ' in log
    decoded=[(int(n),int(status)) for n,status in re.findall(r'Q4R_IMAGE57 phase=decode rows=(\d+) .*?status=(-?\d+)',log)]
    assert decoded==[(857,0)]*7+[(509,0)]*2+[(91,0)],decoded
    assert log.count('Q4R_CARRY63R3 phase=image')==len(decoded)
    assert 'equal=0' not in log and 'GGML_ASSERT' not in log
    assert log.count('Q4R_PIXTRAL63R5 stage=down_in checked=1')==10
    assert log.count('first_nonfinite_patch=-1')==20
    assert 'stage=reject' not in log and 'first_bad_row=' not in log
    assert log.count('overflow_f16=256 nonfinite=0')==8
    # A two-layer synthetic trunk must never qualify as the real Nano.
    assert 'Q4R_FAMILY33 family=other' in log
    assert 'Q4R_WIDTH63R6' not in log and 'Q4R_SPAN63R6' not in log
    print('R6_PROFILE_PASS small_model_excluded=1')
    print('R6_CHAIN_PASS decoded',len(decoded),'rows',sum(x[0] for x in decoded),'healthy_followup=1')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        trial(Path('Complete/hip/llama-server.exe').resolve(),Path(d))
