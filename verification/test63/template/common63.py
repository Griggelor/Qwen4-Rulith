"""Rebuild only the host chat library for the verified Test63 Complete payload."""
from pathlib import Path
import hashlib, importlib.util, json, os, subprocess, sys
root=Path.cwd()
sys.path.insert(0,str(root/'research/test63'))
import stage, sdk
from portable import digest, require, pe

def patch(src):
    path=src/'common/jinja/parser.cpp'
    data=path.read_bytes()
    require(digest(data)=='5a1da297892cf62e9e412c954e0a9e74401d0df13c7acc113887b6d081e8a62d','parser base')
    old=b'        if (is(token::unary_operator)) {'
    new=b'''        // A keyword like "else" is lexed as an identifier, so its following
        // sign may be classified as binary. Here we are expecting an operand.
        // Infix expressions are still handled by parse_additive_expression.
        if (is(token::unary_operator) ||
            (is(token::additive_binary_operator) && (peek().value == "-" || peek().value == "+"))) {'''
    require(data.count(old)==1,'unary guard')
    updated=data.replace(old,new)
    path.write_bytes(updated)
    return dict(path='common/jinja/parser.cpp',before=digest(data),after=digest(updated))

def main():
    work=root/'work'
    recipe=work/'rulith'
    src=recipe/'src/llama.cpp'
    stage.verify(src)
    sdk.verify(work)
    proof=patch(src)
    proof.update(commit=os.environ['GITHUB_SHA'],engine='4dc131e19586fc3042a1c654e1b21e2bc4d1812a')
    os.chdir(recipe)
    spec=importlib.util.spec_from_file_location('release',recipe/'bootstrap/bootstrap.py')
    release=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    original=release.run
    class Done(Exception): pass
    def run(cmd,cwd=None,label='',env=None):
        if label=='cmake':
            # Link dependencies are throwaway. Never package CPU-only ggml/llama.
            assert cmd.count('-DGGML_HIP=ON')==1
            cmd=['-DGGML_HIP=OFF' if s=='-DGGML_HIP=ON' else
                 s+' -DQ4R_BUILD44='+proof['engine']+' -I'+(work/'ort52').as_posix()
                 if s.startswith('-DCMAKE_CXX_FLAGS=') else s for s in cmd]
        if label=='ninja':
            assert list(cmd)[:3]==['cmake','--build',release.BUILD] and env
            subprocess.run([recipe/'toolchain/ninja.exe','-C',release.BUILD,'-j','4','llama-common'],env=env,check=True)
            raise Done()
        return original(cmd,cwd=cwd,label=label,env=env)
    release.run=run
    try: release.build()
    except Done: pass
    else: raise ValueError('missing build')
    stage.verify(src)
    require(digest((src/proof['path']).read_bytes())==proof['after'],'parser changed')
    lib=Path(release.BUILD)/'bin/llama-common.dll'
    data=lib.read_bytes()
    require(b'Q4R_MIX63' in data and pe(data)[1],'common identity')
    dest=work/'common63'
    dest.mkdir()
    (dest/lib.name).write_bytes(data)
    proof.update(sha256=digest(data),size=len(data))
    (dest/'parser.json').write_bytes((json.dumps(proof,indent=2)+'\n').encode())
    print('COMMON63',proof)
if __name__=='__main__': main()
