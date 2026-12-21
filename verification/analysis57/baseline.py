"""Re-run the same synthetic HTTP tokenizer probe on an archived pre-fix launcher."""
from pathlib import Path
import tempfile
import sys
from urllib.error import HTTPError

import nano_http
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test50'))
import compare

exe=compare.validate(compare.archived(55,17441606312),55)
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    try:
        nano_http.run(exe,root,True)
    except HTTPError as exc:
        data=(root/'server.log').read_text(encoding='utf-8',errors='replace')
        if exc.code!=500 or 'regex_error(error_stack)' not in data: raise
        print('REPRODUCED Test55 HTTP 500 and regex_error(error_stack), synthetic inputs only',flush=True)
    else:
        print('Test55 completed all inputs, no failure reproduced',flush=True)
