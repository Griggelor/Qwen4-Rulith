"""CPU contract for positional availability only. No tensors, attention, or loader."""
from collections import deque
from dataclasses import dataclass

TAPS = (0,10,19,29,39)
INPUTS = (1,11,20,30,'readout')
WINDOWS = (4096,)*4+(16384,)
BLOCK = 16


@dataclass(frozen=True)
class Frame:
    position: int
    values: tuple
    epoch: int


class Positions:
    """Track *confirmed* readouts. Draft proposals never evict a valid prefix."""
    def __init__(self):
        self.epoch=0
        self.reset()

    def reset(self):
        self.epoch+=1
        self.end=0
        self.rings=tuple(deque(maxlen=w) for w in WINDOWS)
        self.pending=[]

    def stage(self,position,readouts):
        if (type(position) is not int or position!=self.end+len(self.pending)
                or len(self.pending)>=BLOCK or set(readouts)!=set(INPUTS)
                or any(readouts[k] is None for k in INPUTS)):
            self.pending.clear()
            raise ValueError('incomplete or discontinuous taps')
        self.pending.append(Frame(position,tuple(readouts[k] for k in INPUTS),self.epoch))

    def resolve(self,accepted):
        if type(accepted) is not int or not 0<=accepted<=len(self.pending):
            self.pending.clear()
            raise ValueError('invalid prefix')
        for frame in self.pending[:accepted]:
            for i,ring in enumerate(self.rings):
                ring.append((frame.position,frame.values[i]))
        self.end+=accepted
        self.pending.clear()

    def ready(self,expected,epoch,full_history=True):
        # The fifth layer is full attention. An overwritten position blocks
        # exact use until a separate equivalence proof or full replay exists.
        return (not self.pending and expected==self.end and self.end>0 and epoch==self.epoch
                and (not full_history or self.end<=WINDOWS[-1])
                and all(len(r)==min(w,self.end) and r[-1][0]==self.end-1 and
                        r[0][0]==max(0,self.end-w) for r,w in zip(self.rings,WINDOWS)))

    def rewind(self,end):
        if type(end) is not int or not 0<=end<=self.end:
            raise ValueError('invalid rewind')
        self.pending.clear()
        if end!=self.end:
            self.epoch+=1
            if any(r and r[0][0]>max(0,end-w) for r,w in zip(self.rings,WINDOWS)):
                self.reset()
                return False
            for r in self.rings:
                while r and r[-1][0]>=end:
                    r.pop()
            self.end=end
        return True
