"""Planning model for the logged shapes. All outputs are estimates, not device counters."""
from math import ceil

def attention_pairs(n, window):
    a=min(window,n)
    return a*(a+1)//2+(n-a)*a

def muse(n):
    # Full-layer shape estimate. The last layer may be cropped on actual runs.
    ffn=3*6656*19968*52
    attention=52*6656*(4096*3+256*2)
    pairs=39*attention_pairs(n,2048)+13*attention_pairs(n,n)
    return 2*ffn/1e9,2*attention/1e9,4*32*128*pairs/n/1e9

def nano():
    parts=dict(gdp=32*3072*(3072+9216+4608+1536+1536+24+72),
               mqa=8*3072*(4096+256+256+4096+512+128+4),
               dense=4*3072*12288*2,shared=28*3072*(4096*2+512+768*2),
               expert=28*10*2*768*4096)
    return {k:v*2/1e9 for k,v in parts.items()}

def solve(rate,goal,share):
    remaining=rate/goal-(1-share)
    return (share/remaining) if remaining>0 else None

def main():
    for n in (2047,2048,2049,8806,32768,131072):
        assert attention_pairs(n,2048)==sum(min(2048,x+1) for x in range(n))
    # Conditional ceilings. 40 CU times 512 operations per clock/CU at 2.9 GHz.
    peak8=40*512*2.9/1000
    peak4=2*peak8
    for n in (8806,32768,131072):
        f,q,a=muse(n)
        total=f+q+a
        # Simultaneous perfect efficiency is optimistic. Do not mix the
        # operation counts of the attention and linear paths when changing precision.
        print('Muse',n, 'Gop/token',*(round(x,4) for x in (f,q,a,total)),
              'shape ceiling tok/s', round(1000*peak8/total,1),
              'FFN-only IU4',round(1000/(f/peak4+(q+a)/peak8),1),
              'all linear IU4',round(1000/((f+q)/peak4+a/peak8),1))
    print('Nano',nano(),sum(nano().values()))
    for model,rate in [('Muse',17612/43.588559),('Nano',14718/44.249307)]:
        for goal in (1000,2000):
            print(model,goal,'time to eliminate',round(1-rate/goal,4),
                  'speedup needed at 80/90/95%', [None if v is None else round(v,3)
                  for v in (solve(rate,goal,p) for p in (0.8,0.9,0.95))])
    # Hypothetical one complete weight stream per verification (no extra rereads).
    w=(sum(muse(8806)[:2])*1e9/2+6656*202048)*144/256/1e9
    print('Muse Q4_K GB incl output, ideal ms at 256 GB/s',w,w*1000/256)
    print('Decoded tokens per round for 30/40/50 tok/s at 98.01 ms',
          [round(.09801*r,3) for r in (30,40,50)])
    # n=2048. Logical bytes of intermediate tensors, not measured DRAM traffic.
    print('Muse direct down write+read GiB per 2048',2*4*19968*2048*52/2**30)
    print('Nano concatenations logical read+write GiB per 2048',
          2*4*(3072+9216+3072+9216+4608)*2048*32/2**30)
    for n in (614,1215,2048):
        print('partial n',n,'ratio after splitting aligned prefix',
              (n//512)*512, n%512, ceil(n/128)*128-n)

if __name__=='__main__':
    main()
