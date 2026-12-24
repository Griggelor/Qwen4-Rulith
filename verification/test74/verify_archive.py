"""Audit a downloaded Studio artifact against pinned Test73 and native Test74 inputs."""
import argparse, json, zipfile
from pathlib import Path
from package import assemble, validate, launcher, manifest, hip, common, module, read, require, digest, base

def audit(path,baseline,backend,sha,expected):
    require(digest(path.read_bytes())==expected,'download hash')
    payload=read(path)
    m=validate(payload)
    require(m['test_id']=='Test74' and m['variant']['radeon_profile']=='Fast','profile')
    require(payload==assemble(baseline,backend,sha,payload[launcher]),'reconstruction')
    with zipfile.ZipFile(baseline) as z:
        require(set(z.namelist())==set(payload),'layout')
        diff=sorted(k for k in payload if z.read(k)!=payload[k])
    require(set(diff)=={launcher,'hip/'+hip,manifest,'START_HIER.txt'},'unexpected delta')
    for s in ('Test74-Timing','Test74-Markers','Test74-Base','Test74-Check','Q4R_QUERY74','Q4R_METRICS74','Q4R_LOG68','Q4R_DICT68','Q4R_HIP68','Q4R_PP68','Q4R_TEST68','Q4R_TEST69','Q4R_PACK69','Q4R_STRIPE69','Q4R_D269','Q4R_JIT69','Test71-Base','Test72-Base','Q4R_TEST73','Q4R_GDP73','Q4R_MTP73','Q4R_COPY73','Test73-QKV72','Test73-Copy72','Test73-MTP72','Test73-Base','Test73-NoDict','Test73-Grid','Test73-MTP1','Test73-MTP2','Test73-MTP3','Q4R_TEST72','Q4R_MOE72','Q4R_GDP72','Q4R_MTP72','Q4R_COPY72','Q4R_TRACK72','Q4R_TEST70','Q4R_P170','Q4R_WIDE70','Q4R_MEDIA70','Q4R_GDP70','Q4R_D270','Q4R_YIELD70','Q4R_OBSERVE70','Q4R_TEST71','Q4R_COPY71','Q4R_RANK71','Q4R_PAIR71','Q4R_TRACK71','Q4R_DECODE71','Q4R_P171','Q4R_P271','Test73-Check','Test73-Control'):
        require(s.encode('utf-16le') in payload[launcher],s)
    require(digest(payload['hip/mtmd.dll'])==base['mtmd_sha256'] and m['variant']['pixtral_gemm']=='BF16xBF16_acc_F32','BF16 path')
    return dict(entries=len(payload),expanded_bytes=sum(map(len,payload.values())),manifest=digest(payload[manifest]),
        engine=m['build_id'],launcher=digest(payload[launcher]),dependencies=m['checks']['pe'],
        server_sha256=digest(payload['hip/'+module]),common_sha256=digest(payload['hip/'+common]),
        hip_sha256=digest(payload['hip/'+hip]),mtmd_sha256=digest(payload['hip/mtmd.dll']),
        delta_from_test73=diff,unchanged=len(payload)-len(diff),sha256=expected)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('path','baseline','backend'):
        p.add_argument(arg,type=Path)
    p.add_argument('sha')
    p.add_argument('expected')
    print(json.dumps(audit(**vars(p.parse_args())),indent=2))
