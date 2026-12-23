"""Use the R5 full-precision synthetic weights as the control for R6."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r5'))
from overflow_http import run, compare

for target in (3,413,449):
    ref=run('Old',target,False,12,False)
    compare(run('Complete',target,True,12,False),ref)
    print('R6_OVERFLOW_PASS',target,flush=True)
compare(run('Complete',3,True,1,False),run('Old',3,True,1,False))
