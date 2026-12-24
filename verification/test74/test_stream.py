"""Feed actual C++ replay diagnostics into the matching Python auditor."""
import os,subprocess as sp,tempfile
from pathlib import Path
from test_field74 import sample
from field74 import audit
here=Path(__file__).resolve().parent
def check():
    clean={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','STRIX_'))}
    with tempfile.TemporaryDirectory() as d:
        exe=Path(d)/'probe'
        sp.run(['g++','-std=c++17','-pthread','-Wall','-Werror','-O2',str(here/'test_replay.cpp'),'-o',exe],check=True)
        for q,m in [(1,0),(0,0),(0,1),(0,2)]:
            p=sp.run([exe,str(m),str(q)],env=dict(clean,Q4R_QUERY74=str(q),Q4R_TEST73='1',
                    Q4R_METRICS74=str(m)),capture_output=True,check=True,text=True,timeout=10)
            marks=p.stderr.splitlines()
            assert len(marks)%2==0 and marks[:len(marks)//2]==marks[len(marks)//2:]
            items=[line for line in sample(q,m) if not line.startswith('Q4R_REPLAY74')]
            items=[line.replace('begin_us=110','begin_us=40') for line in items]
            state=audit(items+marks[:len(marks)//2])
            assert state['status']=='OBSERVED',state
            assert state['observed_minimum']['replay']==256
            assert state['observed_minimum']['busy']==128*q
            assert state['attributed_snapshots']['target']==1
            assert audit(items+marks)['status']=='INVALID'
    print('PASS 4 C++/Python trace round trips and mixed-worker rejection')
if __name__=='__main__':check()
