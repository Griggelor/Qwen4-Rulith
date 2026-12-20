"""Re-use only pinned native and Studio inputs from this project."""
from pathlib import Path
import json
import subprocess
import zipfile
from portable import require, digest, PARENT_OUTER, inventory, DLLS

work = Path('work')
for artifact, filename, sha in (
    (17387402473, 'native44.zip', 'adb28dcba94988b7459ff57c8184dc36a6272ab2eb9ca592ad962d6cd6e11515'),
    (17378391117, 'test43.zip', PARENT_OUTER)):
    path = work/filename
    with path.open('xb') as out:
        subprocess.run(['gh','api',f'repos/Griggelor/Qwen4-Rulith/actions/artifacts/{artifact}/zip'],stdout=out,check=True)
    require(digest(path.read_bytes())==sha,filename)
with zipfile.ZipFile(work/'native44.zip') as z:
    require(inventory(z)==DLLS|{'llama-server.exe','source44.json'},'native44 contents')
    require(json.loads(z.read('source44.json'))==json.loads((work/'source44.json').read_bytes()),'parent manifest')
    z.extractall(work/'parent/hip')
