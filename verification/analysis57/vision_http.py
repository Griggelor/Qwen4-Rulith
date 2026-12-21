#!/usr/bin/env python3
"""Exercise sampled Test56 dual/MTP handoffs with a real encoded PNG over HTTP.

Uses the isolated synthetic server from tiny_build.py and the generated tiny
Qwen fixtures. vision_fixture produces an actual LLaVA CLIP+MLP projector; the
standard MTMD implementation decodes the PNG. The weights and output are
random and provide no vision-quality or GPU coverage.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import time
from urllib.request import Request, urlopen

import vision_fixture


def require(condition, message):
    if not condition: raise RuntimeError(message)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--exe',required=True,type=Path,help='isolated tiny CPU llama-server.exe')
    ap.add_argument('--models',required=True,type=Path,help='target.gguf, mtp.gguf and dflash.gguf')
    ap.add_argument('--out',required=True,type=Path,help='scratch directory for projector, PNG and log')
    ap.add_argument('--auto',action='store_true')
    ap.add_argument('--veto',action='store_true')
    ap.add_argument('--parity',action='store_true')
    a=ap.parse_args()
    if a.parity:
        a.auto=True
        reference=run(a,True)
        routed=run(a,False)
        for i,(ref,tokens) in enumerate(zip(reference,routed)):
            assert ref==tokens,('greedy cold/route mismatch',i,[j for j,(x,y) in enumerate(zip(ref,tokens)) if x!=y])
        print('PASS 5 greedy cold target vs routed histories, 80 output IDs',flush=True)
    else:
        run(a,False)

def run(a,target):
    exe=a.exe.resolve(); models=a.models.resolve(); out=a.out.resolve()
    require(exe.is_file(),f'missing server: {exe}')
    for name in ('target.gguf','mtp.gguf','dflash.gguf'): require((models/name).is_file(),f'missing {name}')
    out.mkdir(parents=True,exist_ok=True)
    projector=out/'vision.gguf'; image=out/'image.png'
    vision_fixture.projector(projector); image.write_bytes(vision_fixture.png_bytes())
    encoded=base64.b64encode(image.read_bytes()).decode('ascii')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    cmd=[str(exe),'-m',str(models/'target.gguf'),'--model-draft',str(models/'mtp.gguf'),
         '--spec-type','draft-mtp','--spec-draft-n-max','3','--spec-draft-n-min','0',
         '--mmproj',str(projector),'--no-mmproj-offload','--host','127.0.0.1','--port',str(port),
         '--device','none','-ngl','0','-c','256','-np','1','-b','128','-ub','128',
         '--no-warmup','--fit','off','--flash-attn','on','--threads','1','--threads-batch','1','--load-mode','none','-lv','3','--temp','0.6']
    prefixes=('Q4R_','STRIX_','LLAMA_','GGML_','HIP_','HSA_','ROCBLAS_','TEST56_')
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(prefixes)}
    env['PATH']=str(exe.parent)+os.pathsep+env.get('PATH','')
    env.update(Q4R_PROFILE='1',Q4R_REALTIME45='0',Q4R_LOOKUP32='0',
               TEST56_TINY_DFLASH=str(models/'dflash.gguf'))
    if a.auto or a.veto:
        env.pop('Q4R_REALTIME45')
        env.pop('Q4R_LOOKUP32')
        if a.veto: env['Q4R_VISION57']='0'
    if target:
        # Independent cold control, with the old copying image encoder active.
        cmd=cmd[:3]+['--spec-type','none']+cmd[cmd.index('--mmproj'):]
        env.pop('TEST56_TINY_DFLASH')
        env['Q4R_VISION57']='0'
    image_prefix='abcdefghijklm <__media__> abcdefghijklm '
    prompts=['abcdefghijklm abcdefghijklm',
             {'prompt_string':image_prefix,'multimodal_data':[encoded]},
             {'prompt_string':image_prefix+'abcdefghijklm','multimodal_data':[encoded]},
             'abcdefghijklm abcdefghijklm abc']
    labels=['text','image','image-follow-up','text-after-image']
    if a.auto or a.veto:
        labels.insert(3,'second-image')
        prompts.insert(3,{'prompt_string':image_prefix+' abcdefghijklm <__media__> abcdefghijklm',
            'multimodal_data':[encoded,base64.b64encode(vision_fixture.png_bytes(71)).decode('ascii')]})
    logpath=out/('vision-veto.log' if a.veto else 'vision-auto.log' if a.auto else 'vision-server.log'); results=[]; data=''
    if a.parity: logpath=out/('vision-cold.log' if target else 'vision-greedy.log')
    with logpath.open('w+b') as log:
        proc=subprocess.Popen(cmd,cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            for _ in range(240):
                require(proc.poll() is None,f'server exited early; see {logpath}')
                try:
                    with urlopen(url+'/health',timeout=1) as r:
                        if r.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError(f'server health timeout; see {logpath}')
            # The /completion server intentionally randomizes this marker on each launch.
            with urlopen(url+'/props',timeout=10) as r: marker=json.load(r)['media_marker']
            require(isinstance(marker,str) and marker,'server returned no media marker')
            image_prefix=image_prefix.replace('<__media__>',marker)
            for prompt in prompts:
                if isinstance(prompt,dict):
                    prompt['prompt_string']=prompt['prompt_string'].replace('<__media__>',marker)
            for label,prompt in zip(labels,prompts):
                if label=='image-follow-up': prompt['prompt_string']=image_prefix+results[-1]['content']+' abcdefghijklm'
                if label=='second-image' and a.parity:
                    prompt['prompt_string']=prompts[2]['prompt_string']+results[-1]['content']+' '+marker+' abcdefghijklm'
                body={'prompt':prompt,'n_predict':16,'ignore_eos':True,'cache_prompt':True,
                      'temperature':0.6,'seed':1937,'return_tokens':True,
                      'logit_bias':[[i,30.] for i in range(259,272)]}
                if a.auto or a.veto: body.pop('seed')
                if target: body['cache_prompt']=False
                if a.parity: body['temperature']=0.0
                req=Request(url+'/completion',json.dumps(body).encode(),{'Content-Type':'application/json'})
                try:
                    with urlopen(req,timeout=180) as r: result=json.load(r)
                except Exception as e:
                    print('Failed fixture stage',label,e,flush=True)
                    if hasattr(e,'read'): print(e.read()[:512],flush=True)
                    raise
                require(len(result.get('tokens',[]))==16,f'{label} incomplete: {result}')
                require(not result.get('truncated',False),f'{label} unexpectedly truncated')
                results.append(result)
                print('completed',label,'cache_n',result.get('timings',{}).get('cache_n'),flush=True)
        finally:
            if proc.poll() is None: proc.terminate()
            try: proc.wait(timeout=20)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait(timeout=20)
            log.flush(); log.seek(0); data=log.read().decode('utf-8',errors='replace')
    ids=[r['tokens'] for r in results]
    if target:
        assert len(ids)==5 and all(r['timings']['cache_n']==0 for r in results)
        assert 'Q4R_DUAL_OWNER contexts=' not in data and 'Q4R_ENGINE55 owner=target' in data
        assert len(re.findall(r'Q4R_IMAGE57 phase=decode [^\n]*status=0',data))==4
        return ids
    require('TEST_ONLY_56 synthetic CPU contract' in data, 'isolated test server marker missing')
    require('Q4R_DUAL_OWNER contexts=2 drivers=2' in data, 'real dual drivers not created')
    pattern=(r'Q4R_MODE56 mode=(\w+) changed=(\d+) projector=(\d+) image=(\d+) '
             r'audio=(\d+) unknown=(\d+) sampled=(\d+) pressure=(\d+)')
    modes=re.findall(pattern,data)
    expected=[('dual','0','1','0','0','0','1','0'),('mtp','1','1','1','0','0','1','0'),
              ('mtp','0','1','1','0','0','1','0'),('dual','1','1','0','0','0','1','0')]
    if a.auto or a.veto: expected.insert(3,expected[2])
    if a.parity: expected=[(*m[:-2],'0','0') for m in expected]
    require(modes==expected,f'incorrect mode sequence {modes}; see {logpath}')
    # The second image request must reuse a prefix containing the same media,
    # not merely the text before it. This also proves identical image identity.
    require(results[2].get('timings',{}).get('cache_n',0)>0, 'image follow-up reported no cache reuse')
    media=re.findall(r'Q4R_MEDIA55[^\n]*image=1[^\n]*reused_mask=(\d+)',data)
    require(len(media)>=2 and int(media[1]) & 1,f'image prefix not reused: {media}; see {logpath}')
    if a.auto or a.veto:
        routes=re.findall(r'Q4R_VISION57[^\n]*mask=1 [^\n]*pure_mtp=1 route=(\d) skip_copy=(\d) parked=1',data)
        assert routes==([('0','0')] if a.veto else [('1','1')])*3,routes
        assert 'Q4R_MEDIA55 late_media=1' not in data
        assert len(re.findall(r'Q4R_IMAGE57 phase=decode [^\n]*status=0',data))>=2
        if not a.veto:
            assert 'Q4R_VISION_HISTORY_COPY schema=1 skipped=1' in data
            assert 'Q4R_REALTIME45 active=1 model=1 dict=1' in data
        print('PASS automatic PNG, reused image, second distinct PNG, text, veto=',a.veto,flush=True)
    if a.parity:
        assert int(media[2]) & 1 and results[3]['timings']['cache_n']>results[2]['timings']['cache_n']
        assert len(re.findall(r'Q4R_IMAGE57 phase=decode [^\n]*status=0',data))==2
        print('PASS appended second image reused longer approved prefix, two image decodes',flush=True)
        return ids
    print('PASS synthetic sampled HTTP text -> image -> image follow-up -> text; GPU and real models NOT_RUN',flush=True)
if __name__=='__main__': main()
