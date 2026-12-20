"""Run the panel CPU fixture from an unmodified Test41 tree."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

base=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]).resolve()/'ggml/src/ggml-cuda'
with tempfile.TemporaryDirectory() as work:
    dest=Path(work)/'ggml/src/ggml-cuda'
    dest.mkdir(parents=True)
    name='mmq-config-rdna3-5.cuh'
    shutil.copyfile(src/name,dest/name)
    original=(src/'mmq.cu').read_text(encoding='utf-8')
    anchor='            muse40::pair_launched((long long) ne11, J_best);'
    if original.count(anchor)!=1 or 'panel42::run' in original:
        raise ValueError('Expected Test41 input')
    text=original.replace(anchor,'            if (ne11==512 || ne11==1024 || ne11==2048) '+anchor.strip())
    (dest/'mmq.cu').write_bytes(text.encode())
    subprocess.run([sys.executable,str(base/'test42/panel_test.py'),work],check=True)
