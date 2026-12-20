"""CPU layout and host checks. Takes the Test42 root after the marker edit, before panel42."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('panel42', ROOT / 'research/test42/panel42.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def main(source):
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp/m.BASE).mkdir(parents=True)
        for p in (m.MMQ, m.BASE/'mmq-config-rdna3-5.cuh'):
            shutil.copyfile(source/p, tmp/p)
        path = tmp/m.MMQ
        original = path.read_bytes()
        path.write_bytes(original.replace(m.INSERT.encode(), b''))
        try:
            m.stage(tmp)
            raise AssertionError('missing anchor')
        except ValueError:
            assert not (tmp/m.HEADER).exists()
        path.write_bytes(original)
        assert m.stage(tmp) == [m.MMQ.as_posix(),m.HEADER.as_posix()]
        try:
            m.stage(tmp)
            raise AssertionError('double stage')
        except ValueError:
            pass
        result = path.read_text(encoding='utf-8')
        assert result.index('panel42::run(') > result.index('quantize_mmq_q8_1_cuda(')
        assert result.count(m.PAIRED)==1
        code = (tmp/m.HEADER).read_text(encoding='utf-8')
        launch = '<<<grid, block, lds, stream>>>'
        assert code.count(launch)==1
        template = Path(__file__).with_name('panel_cpu.cpp').read_text(encoding='utf-8')
        cpp, exe = tmp/'panel.cpp', tmp/'panel.exe'
        cpp.write_text(template.replace('// PANEL_CODE',code.replace(launch,'').replace('#pragma once','')),encoding='utf-8')
        flags = ['-std=c++17','-O2']
        if os.getenv('MUSE42_UBSAN')=='1':
            flags += ['-fsanitize=undefined','-fno-sanitize-recover=all']
        subprocess.run([os.environ.get('CXX','c++'),*flags,str(cpp),'-o',str(exe)],check=True)
        env = {k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','MISMATCH','CAPTURE'))}
        check = {'Q4R_MUSE42_PREFILL_CHECK':'1'}
        for mode, extra, hit, full in [
                ('1',{},1,1),('0',{},0,0),('1x',{},0,0),('1',{'Q4R_G5_UP':'128'},0,0),
                ('1',check,1,0),('1',dict(check,CAPTURE='1'),0,0),('1',dict(check,MISMATCH='1'),1,0)]:
            proc = subprocess.run([str(exe),str(hit),str(full)],env=dict(env,Q4R_MUSE42_PREFILL=mode,**extra),
                                  check=True,stderr=subprocess.PIPE)
            assert (b'Q4R_MUSE42_PREFILL_LAUNCH' in proc.stderr)==bool(hit)
            assert (b'pass=1' in proc.stderr)==(extra==check)
            assert (b'skipped=capture' in proc.stderr)==('CAPTURE' in extra)
            assert (b'pass=0' in proc.stderr)==('MISMATCH' in extra)
        print('Panel42 CPU PASS: 7 simulated HIP configurations and negative geometry checks')


if __name__=='__main__':
    main(Path(sys.argv[1]))
