"""Static 32-core XDNA2 research design, 8x256 output, K=2048.

One 1280-byte pair record per K block; 16 shim input streams, each
multicasts to two cores. Each column joins its four 80-word outputs.
No split-K or reduction across cores. No production engine integration.
"""
from pathlib import Path
import sys
import aie.iron as iron
import numpy as np
from aie.iron import ExternalFunction, In, InOut, Kernel, ObjectFifo, Program, Runtime, TaskGroup, Worker
from aie.iron.controlflow import range_
from aie.iron.device import Tile, from_name
from aie.helpers.taplib import TensorAccessPattern
from dma_layout import K_BLOCKS, OUTPUT_WORDS

COLS,ROWS,STREAMS=8,4,16
PAIR_WORDS=320
A_WORDS=STREAMS*K_BLOCKS*PAIR_WORDS
C_WORDS=COLS*ROWS*OUTPUT_WORDS
HERE=Path(__file__).resolve().parent

@iron.jit
def exact_array(A: In,C: InOut):
    rec=np.ndarray[(PAIR_WORDS,),np.dtype[np.int32]]
    out=np.ndarray[(OUTPUT_WORDS,),np.dtype[np.int32]]
    out4=np.ndarray[(ROWS*OUTPUT_WORDS,),np.dtype[np.int32]]
    aty=np.ndarray[(A_WORDS,),np.dtype[np.int32]]
    cty=np.ndarray[(C_WORDS,),np.dtype[np.int32]]
    obj="q4r_q8_exact.o"
    reset=ExternalFunction("q4r_q8_reset",source_file=str(HERE/"q8_exact_core.cc"),
                           arg_types=[],object_file_name=obj,compile_flags=["-O2"])
    steps=[Kernel("q4r_q8_pair_even",obj,[rec]),Kernel("q4r_q8_pair_odd",obj,[rec])]
    store=Kernel("q4r_q8_store",obj,[out])
    inputs,outputs,l1,joins=[],[],{},{}
    for c in range(COLS):
        for h in range(2):
            f=ObjectFifo(rec,name=f"q4r_in_{c}_{h}",depth=4)
            inputs.append(f)
            shared=f.cons().forward(obj_type=rec,name=f"q4r_l1_{c}_{h}",depth=2)
            l1[c,2*h]=l1[c,2*h+1]=shared
        f=ObjectFifo(out4,name=f"q4r_out_{c}",depth=2)
        outputs.append(f)
        pieces=f.prod().join([OUTPUT_WORDS*j for j in range(ROWS)],
                 obj_types=[out]*ROWS,names=[f"q4r_piece_{c}_{j}" for j in range(ROWS)],
                 depths=[2]*ROWS)
        for j in range(ROWS):joins[c,j]=pieces[j]

    def body(a,c,reset,step,store):
        reset()
        for _ in range_(K_BLOCKS):
            x=a.acquire(1)
            step(x)
            a.release(1)
        y=c.acquire(1)
        store(y)
        c.release(1)

    workers=[Worker(body,[l1[c,r].cons(),joins[c,r].prod(),reset,steps[r%2],store],
                    tile=Tile(c,2+r),stack_size=0x1000,dynamic_objfifo_lowering=True)
             for c in range(COLS) for r in range(ROWS)]

    def sequence(A,C,ah,ch):
        tg=TaskGroup()
        for s in range(STREAMS):
            ah[s].fill(A,TensorAccessPattern((A_WORDS,),s*K_BLOCKS*PAIR_WORDS,
                       [1,1,K_BLOCKS,PAIR_WORDS],[0,0,PAIR_WORDS,1]),group=tg)
        for c in range(COLS):
            ch[c].drain(C,TensorAccessPattern((C_WORDS,),c*ROWS*OUTPUT_WORDS,
                        [1,1,1,ROWS*OUTPUT_WORDS],[0,0,0,1]),wait=True,group=tg)
        tg.finish()
    rt=Runtime(sequence,[aty,cty,[f.prod() for f in inputs],[f.cons() for f in outputs]])
    return Program(from_name("npu2",n_cols=None),rt,workers=workers).resolve_program()

def main(out):
    out.mkdir(parents=True,exist_ok=False)
    iron.set_current_device(from_name("npu2",n_cols=None))
    p=exact_array.specialize()
    p.compile(xclbin_path=str(out/"q4r_q8_exact.xclbin"),inst_path=str(out/"instructions.bin"))
if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("usage: exact_array_iron.py NEW_OUTPUT_DIRECTORY")
    main(Path(sys.argv[1]))
