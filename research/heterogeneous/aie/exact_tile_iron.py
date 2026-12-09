"""Uncompiled IRON candidate: one XDNA2 tile, K=2048, one fixed DMA job.

Requires a separately qualified mlir-aie/Peano install. Uses the same
IRON API family as the pinned Gufo reference. No runtime engine dependency.
The design is intentionally not a throughput or full-NPU benchmark.
"""
from pathlib import Path
import sys
import aie.iron as iron
import numpy as np
from aie.iron import ExternalFunction, In, InOut, Kernel, ObjectFifo, Program, Runtime, TaskGroup, Worker
from aie.iron.controlflow import range_
from aie.iron.device import Tile, from_name
from aie.helpers.taplib import TensorAccessPattern
from dma_layout import K_BLOCKS, RECORD_WORDS, OUTPUT_WORDS

HERE=Path(__file__).resolve().parent

@iron.jit
def exact_tile(A: In,C: InOut):
    rec=np.ndarray[(RECORD_WORDS,),np.dtype[np.int32]]
    out=np.ndarray[(OUTPUT_WORDS,),np.dtype[np.int32]]
    entire=np.ndarray[(K_BLOCKS*RECORD_WORDS,),np.dtype[np.int32]]
    obj="q4r_q8_exact.o"
    reset=ExternalFunction("q4r_q8_reset",source_file=str(HERE/"q8_exact_core.cc"),
                           arg_types=[],object_file_name=obj,compile_flags=["-O2"])
    step=Kernel("q4r_q8_record",obj,[rec])
    store=Kernel("q4r_q8_store",obj,[out])
    af=ObjectFifo(rec,name="q4r_exact_input",depth=2)
    cf=ObjectFifo(out,name="q4r_exact_output",depth=2)

    def body(a,c,reset,step,store):
        reset()
        for _ in range_(K_BLOCKS):
            x=a.acquire(1)
            step(x)
            a.release(1)
        y=c.acquire(1)
        store(y)
        c.release(1)

    worker=Worker(body,[af.cons(),cf.prod(),reset,step,store],
                  tile=Tile(0,2),stack_size=0x1000)

    def sequence(A,C,ah,ch):
        tg=TaskGroup()
        ah.fill(A,TensorAccessPattern((K_BLOCKS*RECORD_WORDS,),0,
                [1,1,K_BLOCKS,RECORD_WORDS],[0,0,RECORD_WORDS,1]),group=tg)
        ch.drain(C,TensorAccessPattern((OUTPUT_WORDS,),0,
                [1,1,1,OUTPUT_WORDS],[0,0,0,1]),wait=True,group=tg)
        tg.finish()

    rt=Runtime(sequence,[entire,out,af.prod(),cf.cons()])
    return Program(from_name("npu2",n_cols=None),rt,workers=[worker]).resolve_program()

def main(out):
    out.mkdir(parents=True,exist_ok=False)
    iron.set_current_device(from_name("npu2",n_cols=None))
    p=exact_tile.specialize()
    # Static IRON design (no DispatchTime parameters): v1.4.5 requires
    # both paths, and emits binary uint32 instructions directly.
    p.compile(xclbin_path=str(out/"q4r_q8_exact.xclbin"),
              inst_path=str(out/"instructions.bin"))

if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("usage: exact_tile_iron.py NEW_OUTPUT_DIRECTORY")
    main(Path(sys.argv[1]))
