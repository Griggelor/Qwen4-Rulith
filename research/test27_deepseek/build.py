"""Build the separate DeepSeek server. No Rulith engine source modifications."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

REV = "08c00f2becc85024ef5cb4d705e402bf9a65b0a0"


def main():
    root = Path('work/rulith').resolve()
    sys.path.insert(0, str(root / 'bootstrap'))
    import bootstrap as recipe
    src = Path(recipe.TREE)
    build = Path(recipe.BUILD)
    rev = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=src, text=True).strip()
    if rev != REV or subprocess.check_output(['git', 'status', '--porcelain'], cwd=src):
        raise SystemExit('engine source drift')
    for path, token in [('src/models/deepseek41.cpp', 'engram_hash'),
                        ('common/speculative.cpp', 'draft-dspark'), ('common/arg.cpp', '--moe-cache-mib')]:
        if token not in (src / path).read_text(encoding='utf-8'):
            raise SystemExit('missing ' + token)
    recipe.CMAKE_ARGS += ['-DLLAMA_OPENSSL=OFF', '-DLLAMA_BUILD_UI=OFF', '-DLLAMA_BUILD_APP=OFF',
                          '-DBUILD_SHARED_LIBS=ON', '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON']
    run = recipe.run

    def build_server(cmd, cwd=None, label='', env=None):
        if label == 'ninja':
            commands = json.loads((build / 'compile_commands.json').read_bytes())
            hip = [r for r in commands if r['file'].endswith('.cu')]
            if not hip or not all('gfx1151' in r['command'] for r in hip):
                raise SystemExit('no gfx1151 in all device commands')
            print('HIP files', len(hip), hip[0]['command'])
            cmd = ['cmake', '--build', str(build), '--target', 'llama-server']
        return run(cmd, cwd=cwd, label=label, env=env)

    recipe.run = build_server
    recipe.build()
    out = Path('work/export')
    out.mkdir(parents=True)
    names = [name for name in recipe.RUNTIME_FILES if 'quantize' not in name]
    for name in names:
        shutil.copyfile(build / 'bin' / name, out / name)
    shutil.copyfile(src / 'LICENSE', out / 'LICENSE')
    shutil.copytree(src / 'licenses', out / 'licenses')
    hashes = {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in out.rglob('*') if p.is_file()}
    (out / 'ds41.json').write_text(json.dumps(dict(source=REV, files=hashes, gpu='NOT_RUN'), indent=2))
    print('Internal server build PASS', hashes)


if __name__ == '__main__':
    main()
