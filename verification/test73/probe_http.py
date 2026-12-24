"""CI-only CPU server under the Test34 shape substitution, never a package input."""
import hashlib,json,os,re,shutil,socket,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
from urllib.request import Request,urlopen
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test63/r3'))
import split

def install():
    pin=json.loads((here.parent/'test72/complete.json').read_bytes())
    path=Path('base66.zip')
    with path.open('xb') as f:
        subprocess.run(['gh','api','repos/Griggelor/Qwen4-Rulith/actions/artifacts/'+str(pin['id'])+'/zip'],stdout=f,check=True)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==pin['digest']
    with zipfile.ZipFile(path) as z: z.extractall('Probe')
    for module in ('llama-common.dll','llama-server-impl.dll'):
        shutil.copyfile(Path('work/server73-objects')/module,Path('Probe/hip')/module)

def constant_head(path):
    # Only for the freshly generated Test44 fixture. Construct a positive
    # control whose first two MTP draws can BOTH match the forced target.
    # Preserve the binary and rejection cases as separate tests.
    import struct
    data=bytearray(path.read_bytes())
    def offset(name,a,b):
        tag=split.nano.string(name+'.weight')
        assert data.count(tag)==1
        p=data.index(tag)+len(tag)
        dims,x,y,kind,off=struct.unpack_from('<IQQIQ',data,p)
        assert (dims,x,y,kind)==(2,a,b,0)
        return off,(p+32+31)//32*32
    last,start=offset('blk.2.ffn_down_shexp',128,128)
    assert start+last+4*128*128==len(data)
    def write(name,a,b,values):
        pos=start+offset(name,a,b)[0]
        assert len(values)==a*b and pos+4*a*b<=len(data)
        struct.pack_into('<%df'%len(values),data,pos,*values)
    write('token_embd',128,272,[1.]*(128*272))
    # Each row reads the first input in the token half, never teacher logits.
    write('blk.2.nextn.eh_proj',256,128,([16.]+[0.]*255)*128)
    values=[0.]*(128*272)
    values[259*128:260*128]=[1.]*128
    write('output',128,272,values)
    path.write_bytes(data)

# Printable byte tokens in the tiny Test44 vocabulary. Each predecessor
# has a unique successor, independent of stochastic draft decisions.
CHAIN73=list(range(36,129))

def chain_target(path):
    import struct
    data=bytearray(path.read_bytes())
    def offset(name,shape):
        tag=split.nano.string(name+'.weight')
        assert data.count(tag)==1
        pos=data.index(tag)+len(tag)
        rank,=struct.unpack_from('<I',data,pos)
        assert rank==len(shape)
        *dims,kind,off=struct.unpack_from('<'+'Q'*rank+'IQ',data,pos+4)
        assert dims==shape and kind==0
        return off,(pos+16+8*rank+31)//32*32
    last,start=offset('blk.1.ffn_down_shexp',[128,128])
    assert start+last+4*128*128==len(data)
    # Retain only the three embedding streams at each residual update.
    for layer in (0,1):
        for block in ('attn','ffn'):
            off,_=offset(f'blk.{layer}.hc_{block}_write',[3])
            struct.pack_into('<3f',data,start+off,0.,0.,0.)
    # One-hot input at column i makes the next output row the unique max.
    # No changes to the draft head, admission, sampler, or target verifier.
    for name,ids in [('token_embd',CHAIN73),('output',CHAIN73[1:])]:
        off,_=offset(name,[128,272])
        values=[0.]*(128*272)
        for i,t in enumerate(ids): values[t*128+i]=1.
        struct.pack_into('<%df'%len(values),data,start+off,*values)
    path.write_bytes(data)

def chain_prompt(weak):
    tokens=[1,269]
    if weak:
        # A weak key and ONE correct continuation, then four wrong IDs.
        # After rejection the bonus completes the next distinct key.
        for j in range(0,len(CHAIN73)-4,2):
            tokens+=CHAIN73[j:j+5]+[260,261,262,263]
    return tokens+[270]+CHAIN73[:3]

def probe(root,adapt,shadow,depth=0,positive=False,mode70=0,cost73=False):
    exe=Path('Probe/hip/llama-server.exe').resolve()
    extra=bool(os.getenv('PROBE68'))
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
    env.update(PATH=str(exe.parent)+os.pathsep+env.get('PATH',''),Q4R_TEST34_SMALL='1',Q4R_D269='check' if shadow or extra else '1',Q4R_JIT69='1',Q4R_EMBED69='1',Q4R_MIX67=str(int(depth>0)),
        STRIX_SPEC_ADAPT=str(adapt),Q4R_SHADOW32=str(shadow),Q4R_NANO_TABLE62='1',Q4R_TRACE63='1',Q4R_LOG68='1',Q4R_DICT68='1' if extra else '0',Q4R_PP68='1')
    env.update(Q4R_TEST73='1',Q4R_COPY73='1',Q4R_MTP73='1')
    env.update(Q4R_TEST72='1',Q4R_MTP72='1',Q4R_COPY72='1',Q4R_TRACK72='1')
    env.update(Q4R_COPY71='1', Q4R_PAIR71='1', Q4R_TRACK71='1', Q4R_RANK71='1', Q4R_MEDIA70='1', Q4R_OBSERVE70='1', Q4R_YIELD70='1' if mode70 else '0')
    if mode70:
        env.update(Q4R_D270='check',Q4R_D269='check')
        del env['Q4R_EMBED69']
    if mode70==3:
        env['Q4R_FIXTURE70_RESERVE']='1'
    if depth:
        env.update(Q4R_MIX67_AFTER=str(depth),Q4R_NANO_MIX63='1',Q4R_TEST67='1')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    cmd=[str(exe),'-m',str(root/'target.gguf'),'-md',str(root/'head.gguf'),'--port',str(port),'--host','127.0.0.1',
         '--device','none','-ngl','0','-c','2048','-np','1','-b','1024','-ub','1024','--no-warmup','--fit','off',
         '--flash-attn','on','--threads','2','--load-mode','none','--spec-type','draft-mtp','--spec-draft-n-max','3','--spec-draft-n-min','0']
    if mode70:
        cmd+=['--spec-draft-sampling','probabilistic']
        if mode70==2:
            cmd[cmd.index('-b')+1]=cmd[cmd.index('-ub')+1]='2048'
            cmd[cmd.index('-c')+1]='8192'
            cmd+=['--ctx-checkpoints','0']
    count=2 if cost73 else 32 if positive else 3
    url='http://127.0.0.1:'+str(port)
    with (root/'trial.log').open('w+b') as out:
        p=subprocess.Popen(cmd,cwd=root,env=env,stdout=out,stderr=subprocess.STDOUT)
        try:
            for _ in range(160):
                assert p.poll() is None
                try:
                    with urlopen(url+'/health',timeout=2) as res:
                        if res.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            for i in range(count):
                # First offer has a deliberately wrong continuation. The next
                # requests test prefix reuse, long exact spans and fixed seed.
                tokens=[1]+[259]*4+[260]*8+[259]*3 if not i else [1]+[259]*96
                if depth:
                    # Binary head yields 259 or 260. Only the hypothetical key
                    # after a prefix of that length has a matching continuation.
                    # All branches exercise the usual accept/reject path.
                    from itertools import product
                    tokens=[1]
                    for prefix in product((259,260),repeat=depth):
                        tokens+=[259]*(4-depth)+list(prefix)+[259 if i else 260,259,263]
                    tokens+=[268,259,259]
                if extra:
                    tokens=[1,269,261,262,259,259,259,267,261,262,259,259,259,268,261,262]
                if mode70==2:
                    tokens=[1]+[259]*6000
                if mode70==3:
                    # The target always emits 259. On request two the first
                    # offer of the second window must be corrected by it.
                    key=list(range(261,270))
                    text=[259]*48
                    if i==1:text[7]=260
                    tokens=[1,260]+key+text+[270]+key
                body=dict(prompt=tokens,n_predict=64,ignore_eos=True,temperature=.7,top_k=1,
                          cache_prompt=mode70!=2,return_tokens=True,logit_bias=[[259,1000],[271,False]])
                if positive:
                    # An asymmetric four-token key can only match once the
                    # entire prefix was drawn. No change to model or sampler.
                    goal=259+(i%2)
                    anchor=261+(i//2)%8
                    pad=[263,264,265,266]*(i//16)+[269,270]
                    tokens=[1,anchor,goal,goal,goal,goal,goal,270]+pad+[anchor]+[goal]*(2-depth)
                    body.update(prompt=tokens,n_predict=16,logit_bias=[[goal,1000],[271,False]])
                elif i==2: body['seed']=77
                if cost73:
                    body.update(prompt=chain_prompt(i==1),n_predict=len(CHAIN73)-3,
                                cache_prompt=False,logit_bias=[[271,False]])
                req=Request(url+'/completion',json.dumps(body).encode(),{'Content-Type':'application/json'})
                with urlopen(req,timeout=60) as res: result=json.loads(res.read())
                expected=CHAIN73[3:] if cost73 else [goal]*16 if positive else [259]*64
                assert result['tokens']==expected, ('target mismatch',i,len(result['tokens']))
        finally:
            if p.poll() is None: p.terminate()
            p.wait(timeout=30)
            out.seek(0)
            log=out.read().decode(errors='replace')
            for line in log.splitlines():
                if any(k in line for k in ('Q4R_COPY73','Q4R_MTP73','Q4R_LOAD72','Q4R_STEP72','Q4R_MTP72','Q4R_COPY72','Q4R_DIST71','Q4R_COPY71','Q4R_PAIR71','Q4R_TRACK71','Q4R_RANK71','Q4R_EMBED70','Q4R_MEDIA70','Q4R_D270','Q4R_DIST70','Q4R_GATE70D','Q4R_PP70','Q4R_PP68','Q4R_YIELD70','Q4R_JIT69','Q4R_D269','Q4R_ROUND68','Q4R_END68','Q4R_DICT68','Q4R_GATE68','Q4R_BOUND67','Q4R_NANO62 decision','Q4R_MIX67','Q4R_CHAIN67','Q4R_COPY43','Q4R_WIDTH66','Q4R_ADMIT66','Q4R_DICT66','Q4R_END55','Q4R_NANO61 admission','Q4R_TEST64','GGML_ASSERT','error:')): print(line)
    def records(tag):
        return [dict(re.findall(r'(\w+)=(\d+)',line)) for line in log.splitlines() if tag+' ' in line]
    assert len(records('Q4R_END68'))==count, 'request records'
    assert records('Q4R_GATE68') and records('Q4R_ROUND68'), 'missing strategy diagnostics'
    assert re.search(r'Q4R_LOAD72 options=\d+ mode=none env=0',log), 'direct-read policy'
    copies=records('Q4R_COPY72')
    widths=records('Q4R_MTP72')
    assert len(copies)==len(widths)>0
    assert {row['req'] for row in copies}=={row['req'] for row in widths}
    for r in copies:
        used=sum(int(z['rounds']) for z in records('Q4R_COPY72_ARM') if r['req']==z['req'])
        assert used+sum(int(r[k]) for k in ('mtp','mixed','invalid'))==int(r['weak'])
    for row in records('Q4R_MTP72_ARM'):
        assert 0<int(row['rounds'])<=int(row['steps'])<=(1+int(row['width']))*int(row['rounds'])
    for tag,parents in [('Q4R_MTP73',widths),('Q4R_COPY73',[r for r in copies if int(r['enabled'])])]:
        reports=records(tag)
        assert [x['req'] for x in reports]==[r['req'] for r in parents]
        for x,r in zip(reports,parents):
            z={k:int(v) for k,v in x.items()}
            if tag=='Q4R_COPY73':
                arms=[a for a in records('Q4R_COPY72_ARM') if a['req']==r['req']]
                for w in (2,3,5):
                    assert z['w'+str(w)]==sum(int(a['rounds']) for a in arms if int(a['width'])==w)
                assert z['eligible']==z['w2']+z['w3']+z['w5']>=z['probes']+z['ready']
                assert z['changed']<=z['ready'] and z['changed']+z['probes']<=int(r['changed'])
            else:
                assert z['enabled']==int(r['enabled'])
                assert z['pure']<=z['selected'] and z['pure72']<=z['selected72']
                assert z['selected']+z['overridden']==z['proposed']<=z['pairs']<=int(r['sparse'])
                assert z['selected72']+z['overridden72']==int(r['changed'])
    if mode70:
        assert any(int(x['enabled']) for x in copies)
        assert any(int(x['enabled']) for x in widths)
    if shadow:
        assert not any(int(x['enabled']) for x in copies+widths)
    phases=records('Q4R_TRACK71')
    assert phases and len(phases)==len(records('Q4R_ROUND68'))
    for t,b in zip(phases,records('Q4R_ROUND68')):
        assert (t['req'],t['width'],t['rounds'])==(b['req'],b['width'],b['rounds'])
        assert sum(int(t['n'+str(j)]) for j in range(6))==int(b['rounds'])
        assert sum(j*int(t['n'+str(j)]) for j in range(6))==int(b['kept'])
        assert int(t['mapped'])<=int(b['rounds'])
        if t['mapped']==b['rounds']:
            assert sum(int(t[k+'_us']) for k in ('pre','target','post'))==int(b['us'])
    assert any(int(x['mapped'])>0 for x in phases)
    steps=records('Q4R_STEP72')
    assert len(steps)==sum(int(x['rounds']) for x in phases)
    assert sum(int(x['mapped']) for x in steps)==sum(int(x['mapped']) for x in phases)
    assert sum(int(x['target_us']) for x in steps if int(x['mapped']))==sum(int(x['target_us']) for x in phases)
    assert len({(x['req'],x['round']) for x in steps})==len(steps)
    print('PASS72 accounting',len(steps), 'rounds',len(copies),'dictionary reports',flush=True)
    if cost73:
        assert 'GGML_ASSERT' not in log and 'Q4R_MTP63R2 pause=1' not in log
        pure,weak=records('Q4R_COPY73')
        assert pure['req']!=weak['req'] and int(pure['eligible'])==0
        assert all(x['route']=='0' for x in steps if x['req']==pure['req'])
        mtp=sum(int(a['rounds']) for a in records('Q4R_MTP72_ARM') if a['req']==pure['req'])
        assert mtp>3 and int(weak['eligible'])>=6, 'missing repeated cost observations'
        print('PASS73_COST pure_req='+pure['req'],'weak_req='+weak['req'],
              'pure_observations='+str(mtp),'weak_observations='+weak['eligible'],flush=True)
        return
    media=records('Q4R_MEDIA70')
    assert media and all(int(m['valid']) and int(m['new_rows'])==int(m['cached_rows'])==0 for m in media)
    report=records('Q4R_JIT69')
    if not shadow:
        pairs=records('Q4R_PAIR71')
        assert len(pairs)==len(report) and all(int(r['added'])<=int(r['eligible'])<=int(r['rounds']) for r in pairs)
        for pair,orig in zip(pairs,report):
            assert not int(pair['stop']) and bool(int(pair['single']))==(int(orig['candidates'])==1)
            assert not int(pair['single']) or (int(pair['rounds'])==1 and not int(pair['added']))
        assert report and all(int(r['hits'])<=int(r['covered'])<=int(r['tested']) for r in report)
        print('OBS69 trials',sum(int(r['tested']) for r in report),'updates',sum(int(r['added'])+int(r['rejected']) for r in report),flush=True)
    else:
        assert not report
    if mode70:
        assert all(m['media']=='0' for m in records('Q4R_END68'))
        assert records('Q4R_YIELD70') and records('Q4R_GATE70D')
        assert any(int(x['probabilistic'])==1 for x in records('Q4R_GATE70D'))
        dist=records('Q4R_DIST70')
        times=records('Q4R_DIST71')
        assert times and [x['rows'] for x in times]==[x['rows'] for x in dist]
        assert all(int(x['late_us'])==0 for x in times)
        print('OBS70 mode',mode70,'checks',max([int(x['checked']) for x in dist]+[0]),'plans',len(records('Q4R_PP68')),flush=True)
        assert any(int(x['active'])==2 for x in records('Q4R_GATE70D'))
        if mode70==1:
            assert any(int(x['checked'])>0 for x in dist)
        if mode70==2:
            plans=records('Q4R_PP68')
            assert any(x['phase']=='1' and x['actual_limit']=='2048' for x in plans), plans
            assert any(x['phase']=='2' and x['actual_limit']=='1905' for x in plans), plans
            return
        if mode70==3:
            assert any(r.get('rollback')=='5' for r in records('Q4R_WIDTH66'))
            assert any(r.get('configured')=='3' and r.get('initialized')=='3' and
                       r.get('cap')=='5' and r.get('outputs')=='6' for r in records('Q4R_COPY43'))
            good,bad=records('Q4R_YIELD70')
            assert int(good['windows'])>=4 and int(good['kept'])>=20,good
            control,trial=records('Q4R_COPY71')
            assert int(trial['learned'])>0 and int(trial['matched'])>0,trial
            assert int(trial['matched'])==sum(int(trial[k]) for k in ('rerouted','trimmed','skipped'))
            short,long=records('Q4R_DICT66')[:2]
            print('OBS71',short,long,flush=True)
            assert int(long['offered'])<177 and int(long['kept'])>=27,long
            assert all(int(x['repairs'])==0 for x in records('Q4R_DICT66'))
            assert [a['dict'] for a in records('Q4R_ADMIT66')]==['1','1','0']
            return
    if extra:
        r=records('Q4R_DICT68')
        assert len(r)==2 and all(int(x['verified'])>0 and int(x['kept'])>=2 for x in r),r
        print('PASS68 split CPU two observations and verified trigrams',r,flush=True)
        return
    if positive:
        stats=records('Q4R_MIX67')
        chain=records('Q4R_CHAIN67')
        assert len(stats)==32 and 'GGML_ASSERT' not in log and 'Q4R_MTP63R2 pause=1' not in log
        full=[s for s in chain if int(s['prefix'])==depth and int(s['tail'])==3-depth and
              int(s['kept'])==3 and int(s['origin'])==1 and int(s['round'])==1]
        if positive=='constant':
            assert len(full)==16 and sum(int(s['kept']) for s in stats)>=16*(3-depth)
        elif depth==1:
            assert full and sum(int(s['kept']) for s in stats)>0
        print('OBS67 positive fixture',positive,'prefix',depth,'fully accepted',len(full),flush=True)
        if positive=='constant': print('PASS67 full acceptance prefix',depth,'rounds',len(full),'requests',len(stats),flush=True)
        return
    assert [a['dict'] for a in records('Q4R_ADMIT66')]==['1','1','0']
    if depth:
        stats=records('Q4R_MIX67')
        assert len(stats)==2 and all(int(s['after'])==depth and int(s['hits'+str(depth)])>0 for s in stats)
        chain=records('Q4R_CHAIN67')
        assert all(int(s['prefix'])==depth and int(s['tail'])>0 and
                   int(s['prefix'])+int(s['tail'])<=int(s['requested'])<=3 and
                   int(s['origin']) in (1,2) for s in chain)
        if shadow:
            assert not chain and all(int(s['mixed'])==0 for s in stats)
        else:
            assert len(chain)==sum(int(s['mixed']) for s in stats)>=2
            assert all(int(s['mixed'])>=1 for s in stats)
            assert all(int(s['prefix'])==depth*int(s['mixed']) for s in stats)
        assert 'GGML_ASSERT' not in log
        print('PASS67 mixed HTTP prefix',depth,'shadow',shadow,'chains',len(chain),flush=True)
        return
    r=records('Q4R_DICT66')
    assert len(r)==2 and all(int(x['matches'])>0 and int(x['shadow'])==shadow for x in r)
    if shadow: assert all(int(x['verified'])==0 for x in r)
    else:
        assert int(r[0]['kept'])<int(r[0]['offered'])
        assert all(int(x['kept'])>0 for x in r)
    assert 'GGML_ASSERT' not in log
    print('PASS66 CPU split HTTP',adapt,shadow)
if __name__=='__main__':
    install()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        split.poison=lambda *args:None
        split.split(root)
        for a,b in [(1,0),(0,0),(1,1)]: probe(root,a,b)

        probe(root,1,0,mode70=1)
        probe(root,1,0,mode70=3)
        # This synthetic model advertises a 2048-position training bound.
        # Give just this isolated pair room for a cold, repeated 6001-row prompt.
        for part in ('target.gguf','head.gguf'):
            file=root/part
            data=file.read_bytes()
            key=split.nano.kv('nemochonk.context_length',4,2048)
            assert data.count(key)==1
            file.write_bytes(data.replace(key,split.nano.kv('nemochonk.context_length',4,8192)))
        probe(root,1,0,mode70=2)
        split.split(root)
        os.environ['PROBE68']='1'
        probe(root,0,0)
        del os.environ['PROBE68']
        # Rerun with the original Test44 two-row head and the same CPU shape.
        generate=split.nano.generate
        split.nano.generate=lambda path: generate(path,binary=True)
        split.split(root)
        for depth in (1,2):
            probe(root,0,0,depth)
            probe(root,0,1,depth)
            probe(root,0,0,depth,positive='binary')
        constant_head(root/'head.gguf')
        for depth in (1,2):
            probe(root,0,0,depth,positive='constant')

        print('BEGIN73_COST',flush=True)
        chain_target(root/'target.gguf')
        probe(root,1,0,mode70=3,cost73=True)
        print('END73_COST',flush=True)
