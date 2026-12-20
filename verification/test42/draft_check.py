"""Stage the supplied Test41 tree in a temporary directory, then run CPU checks."""
from pathlib import Path
import importlib.util
import shutil
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[2]
source = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else repo.parent/'trial41/src'
spec = importlib.util.spec_from_file_location('draft42', repo/'research/test42/draft42.py')
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td); dest=tmp/'tools/server'; dest.mkdir(parents=True)
    for name in ('server-context.cpp','muse39.h'):
        shutil.copyfile(source/'tools/server'/name, dest/name)
    assert mod.stage(tmp)==[mod.SERVER,mod.HEADER]
    text=(tmp/mod.SERVER).read_text()
    assert 'Q4R_DRAFT42 schema=1 active=%d' in text
    assert 'Q4R_MUSE39_LEARN chosen=%d offered=%d yield=%d us=%lld samples=%d best_tps=%.3f' in text
    subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=undefined', '-I',str(dest), str(repo/'verification/test42/draft42.cpp'),'-o',str(tmp/'check')],check=True)
    subprocess.run([str(tmp/'check')],check=True)
print('draft42 stage and CPU PASS')
