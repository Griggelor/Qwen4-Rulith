"""Verify the exact workflow and artifact identities before staging."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import time

ROOT=Path(__file__).resolve().parents[2]
repo=os.environ['GITHUB_REPOSITORY']
pins=json.loads(Path(__file__).with_name('pins.json').read_bytes())

def api(path):
    return json.loads(subprocess.check_output(['gh','api','repos/'+repo+'/actions/'+path]))

def check_source(commit,paths):
    subprocess.run(['git','diff','--exit-code','--no-ext-diff',commit,'HEAD','--',*paths],check=True)

for name,item in pins['checks'].items():
    deadline=time.monotonic()+900
    while True:
        run=api('runs/'+str(item['run']))
        if run['status']=='completed':break
        if time.monotonic()>deadline:raise SystemExit(name+' qualification timeout')
        time.sleep(20)
    if (run['head_sha']!=item['commit'] or run['head_branch']!=item['branch']
        or run['path']!=item['workflow'] or run['conclusion']!='success'
        or run['head_repository']['full_name']!=repo or run['repository']['full_name']!=repo):
        raise SystemExit(name+' workflow provenance mismatch')
    check_source(item['commit'],[item['workflow'],*item['paths']])
    if 'artifact' not in item:continue
    a=api('artifacts/'+str(item['artifact']))
    if (a['expired'] or a['name']!=item['name'] or a['workflow_run']['id']!=item['run']
        or a['workflow_run']['head_sha']!=item['commit'] or a['digest']!='sha256:'+item['sha256']
        or a['size_in_bytes']!=item['bytes']):
        raise SystemExit('artifact identity mismatch')
    dst=ROOT/'work'/(name+'.zip')
    with dst.open('xb') as f:
        subprocess.run(['gh','api','repos/'+repo+'/actions/artifacts/'+str(item['artifact'])+'/zip'],
                       stdout=f,check=True)
    with dst.open('rb') as f:
        if dst.stat().st_size!=item['bytes'] or hashlib.file_digest(f,'sha256').hexdigest()!=item['sha256']:
            raise SystemExit('download mismatch')
    print(name,item['artifact'],'PASS')
