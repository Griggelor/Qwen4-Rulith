"""Compose disjoint selectors on the pinned Test72 server."""
from pathlib import Path
import hashlib,json,sys
import copy73,width73
here=Path(__file__).resolve().parent
pins=json.loads((here.parent/'test72/server.json').read_bytes())['server']
def record(b):
    return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def install(src,fixture=False):
    key='tools/server/server-context.cpp'
    data=(src/key).read_bytes()
    if not fixture and record(data)!=pins[key]: raise ValueError('Test72 context pin')
    s=data.decode().replace('\r\n','\n')
    out=copy73.transform(width73.transform(s,fixture),fixture)
    if out!=width73.transform(copy73.transform(s,fixture),fixture):
        raise ValueError('selector overlap')
    b=(out.replace('\n','\r\n') if b'\r\n' in data else out).encode()
    (src/key).write_bytes(b)
    return {key:record(b)}
