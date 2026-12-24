"""Join sampled graph intervals to unique host windows without guessing by row count."""
from collections import Counter,defaultdict
import re
from statistics import median

BINS='index topk mask fa moe gdn other head dense gather copy conv norm'.split()
MARK=re.compile(r'\bQ4R_(GRAPH63R6|SPAN63R6|GPU62|CHAIN67)\s+(.*)')
def guard(test):
    if not test: raise ValueError('bad timeline')

class Timeline:
    def __init__(self):
        self.windows=[]
        self.chains=defaultdict(Counter)
        self.frames={}
        self.raw={}
        self.bad=set()
        self.skips=Counter()
    def feed(self,line):
        match=MARK.search(line)
        if not match: return
        tag,body=match.groups()
        items=re.findall(r'\b(\w+)=(\S+)',body)
        data=dict(items)
        def num(key):
            guard(re.fullmatch(r'[0-9]{1,19}',data[key]))
            return int(data[key])
        def us(key):
            guard(re.fullmatch(r'[0-9]{1,15}(?:\.[0-9]{1,6})?',data[key+'_us']))
            return float(data[key+'_us'])
        try:
            guard(len(items)==len(data))
            if tag=='SPAN63R6':
                start,end=num('begin_us'),num('end_us')
                phase=data['phase']
                guard(phase in ('carry','target','draft','verify') and end>=start)
                kind=('pp_' if num('round')==0 else 'tg_')+phase
                self.windows.append((start,end,num('req'),kind,num('status')))
            elif tag=='CHAIN67':
                p,t,k=num('prefix'),num('tail'),num('kept')
                guard(p in (1,2) and t>=1 and p+t<=3 and k<=p+t)
                source={1:'suffix',2:'confirmed',3:'rejected'}[num('origin')]
                self.chains[num('req'),source,p,t].update(rounds=1,reached=int(k>=p),kept=max(0,k-p),
                    elapsed_us=num('through_us'),steps=k+1)
            else:
                i=num('sample')
                dest=self.frames if tag=='GRAPH63R6' else self.raw
                if i in dest:
                    self.bad.add(i)
                    self.skips['duplicate']+=1
                    return
                if tag=='GRAPH63R6':
                    self.frames[i]=(num('tick_us'),num('first_rows'))
                    return
                if num('invalid') or num('limited'):
                    self.bad.add(i)
                    self.skips['incomplete_gpu_interval']+=1
                    return
                parts={name:us(name) for name in BINS}
                span=us('span')
                # 13 components rounded independently. W1/W2 are subdivisions of MoE.
                guard(span>0 and abs(sum(parts.values())-span)<=0.08)
                guard(us('w1')+us('w2')<=parts['moe']+.02)
                self.raw[i]=(num('first_rows'),Counter(parts,span=span,marker=us('marker'),w1=us('w1'),w2=us('w2')))
        except (ValueError,KeyError,OverflowError):
            if tag in ('GRAPH63R6','GPU62') and re.fullmatch('[0-9]{1,19}',data.get('sample','')):
                self.bad.add(int(data['sample']))
            self.skips['malformed_'+tag]+=1
    def report(self,eligible):
        windows=sorted(self.windows)
        host=defaultdict(list)
        for start,end,req,kind,status in windows:
            if status or req not in eligible: continue
            host[kind].append(end-start)
        active=[]
        index=0
        by_phase=defaultdict(Counter)
        for tick,i,rows in sorted((tick,i,rows) for i,(tick,rows) in self.frames.items()):
            if i in self.bad: continue
            if i not in self.raw or rows!=self.raw[i][0]:
                self.skips['missing_or_mismatched_gpu']+=1
                continue
            while index<len(windows) and windows[index][0]<=tick:
                active.append(windows[index])
                index+=1
            active=[w for w in active if w[1]>=tick]
            if len(active)!=1:
                self.skips['overlap' if active else 'outside_host_window']+=1
                continue
            start,end,req,kind,status=active[0]
            if status or req not in eligible:
                self.skips['excluded_window']+=1
                continue
            by_phase[kind].update(self.raw[i][1])
            by_phase[kind]['samples']+=1
        self.skips['missing_graph']+=len(self.raw.keys()-self.frames.keys())
        phases={}
        for kind,b in sorted(by_phase.items()):
            phases[kind]=dict(samples=b['samples'],mean_span_us=round(b['span']/b['samples'],2),
                marker_us=round(b['marker'],2),w1_us=round(b['w1'],2),w2_us=round(b['w2'],2),
                sampled_share_pct={key:round(100*b[key]/b['span'],2) for key in sorted(BINS,key=b.get,reverse=True)})
        chains=defaultdict(Counter)
        for (req,source,p,t),v in self.chains.items():
            if req in eligible: chains[source,p,t].update(v)
        return dict(skips=dict(+self.skips),sampled_graphs=phases,
            host_windows={k:dict(n=len(v),median_us=median(v),sum_us=sum(v)) for k,v in sorted(host.items())},
            mixed_rounds=[dict(origin=origin,prefix=p,tail=t,**v,
                us_per_step=round(v['elapsed_us']/v['steps'],2)) for (origin,p,t),v in sorted(chains.items())])
