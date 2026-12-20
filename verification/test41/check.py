"""Compile the shipped history/lookup/chat code with miniature committed histories."""
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(sys.argv[1]).resolve()
srv=root/'tools/server'
s=(srv/'server-context.cpp').read_text(encoding='utf-8')
code=s[s.index('struct q4r_lookup32 {'):s.index('struct server_slot {')]
for token in ('#include "flash41.h"', 'flash.find(slot.prompt.tokens', 'slot.chat37.fallback(flash.ids,',
              'slot.flash41.active ? "flash"', 'Q4R_FLASH_CHAT41 schema=1', 'Q4R_FLASH_INDEX41 builds=',
              'slot.lookup32.second36=q4r_feature_on(flash.active', 'slot.flash41.invalidate();',
              'slot.spec_sample.width32=lk.width;', 'if(lk.enabled && slot.spec_sampling && d_max<=3 && !slot.spec_is_replay)'):
    if token not in s: raise ValueError('missing integration: '+token)
if s.count('slot.flash41.invalidate();')!=2: raise ValueError('restore or shift invalidation')
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    (p/'lookup.inc').write_text(code, encoding='utf-8')
    exe=p/'test41.exe'
    subprocess.run([sys.argv[2],'-std=c++17','-O2','-Wall','-Wextra','-Werror',
                    '-I'+str(p),'-I'+str(srv),'-I'+str(root/'common'),
                    str(Path(__file__).with_name('flash.cpp')),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
