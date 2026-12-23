"""Strict structural audit of one R6 server process replaying the R5 image sequence."""
import json
import re
import sys
from r6_trace import summarize, require
from vision_r4 import summary

GRIDS=[(32,26)]*7+[(29,17)]*2+[(22,4)]
ORDER=('graph','down_in','down_out','encode','predecode','image','decode')


def audit(lines):
    order=[]
    submitted=set()
    images=total=encode=decode=responses=0
    position=None
    seen_outlier=config=False
    for line in lines:
        match=re.search(r'\bQ4R_(\w+) (.*)',line)
        if not match:
            continue
        tag,body=match.groups()
        if tag not in ('HIP63R6','PIXTRAL63R5','IMAGE57','VISION63R4','CARRY63R3','END55'):
            continue
        pairs=re.findall(r'\b(\w+)=([^\s]+)',body)
        d=dict(pairs)
        require(len(d)==len(pairs))
        def n(k):
            require(re.fullmatch(r'\d{1,18}',d[k]))
            return int(d[k])
        if tag=='HIP63R6':
            require(summarize([line])['vision_dispatch']['submitted_or_captured']==1)
            submitted.add(n('patches'))
            continue
        if tag=='END55':
            require(not order and n('cancelled')==0 and n('gen')==n('stream_through')>0)
            if images:
                require(images>=9)
                responses+=1
            continue
        event=d.get('phase',d.get('stage'))
        if tag=='CARRY63R3' and event!='image':
            continue
        if tag=='VISION63R4' and event=='config':
            require(not config and not images and not order and n('gpu_requested')==1)
            config=True
            continue
        if tag=='VISION63R4' and event=='op':
            require(d.get('checked')=='1' and d['first_bad']=='-1')
            continue
        require(config and event in {'PIXTRAL63R5':ORDER[:3], 'IMAGE57':('encode','decode'),
                    'VISION63R4':('predecode',),'CARRY63R3':('image',)}[tag])
        require(images<len(GRIDS) and ORDER[len(order)]==event)
        order.append(event)
        x,y=GRIDS[images]
        patches=4*x*y
        rows=(x+1)*y-1
        if tag=='PIXTRAL63R5':
            record,=summary([line])['pixtral']
            if event=='graph':
                require(patches in submitted and record['backend']=='hip' and
                        (n('grid_x'),n('grid_y'),n('layers'),n('weight'),n('lhs'),n('rhs'))==(x,y,30,1,0,0))
            else:
                require(event in ('down_in','down_out') and n('nonfinite')==0 and
                        record['first_nonfinite_patch']==-1 and record['first_patch']<patches and
                        n('elements')==patches*(6144 if event=='down_in' else 2048))
                if images==2 and event=='down_in':
                    seen_outlier=record['overflow_f16']>0 and record['max_abs']>=65520
        elif tag=='VISION63R4':
            require(event=='predecode' and d['route']=='gpu' and n('ok')==1 and
                    n('width')==3072 and n('rows')==rows)
            position=n('idx')
        elif tag=='CARRY63R3':
            require(n('equal')==1 and n('rows')==rows and n('expected')==n('actual')==position+rows-1)
        elif event=='encode':
            require(n('chunks')==1 and n('status')==0)
            encode+=n('us')
        else:
            require(event=='decode' and n('rows')==rows and n('status')==0 and
                    n('pos_start')==position and n('pos_end')==position+rows)
            decode+=n('us')
            total+=rows
            images+=1
            order.clear()
            if images==10:
                require(responses>0)
                responses=0
    require(images==10 and responses>0 and not order)
    return dict(gpu_sequence='PASS',third_input_overflow=seen_outlier,images=images,rows=total,
                encode_us=encode,decode_us=decode,quality='NOT_RUN',kernel_replay_identity='NOT_RUN')


if __name__=='__main__':
    try:
        require(len(sys.argv)==2)
        with open(sys.argv[1],encoding='utf-8-sig',errors='replace') as f:
            print(json.dumps(audit(f),indent=2))
    except (ValueError,TypeError,KeyError,OSError,OverflowError):
        sys.exit('BLOCKED: missing or inconsistent R6 image sequence')
