#!/usr/bin/env python3
"""Windows CPU smoke against a Test44 HIP installation, using synthetic data.

Uses the Test43 branch's portable/profile_probe.py and verification/test35 and
verification/test36 fixtures. This does not enable the isolated test-only Muse
admission contract and makes no GPU, real-model or throughput claim.
"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[2]


def load(name, path):
    if not path.is_file():
        raise FileNotFoundError(f"required Test43 fixture missing: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def clean_environment(hip):
    # Reject inherited model, profile, probe and backend configuration so the
    # result describes this run rather than the CI runner's shell state.
    prefixes = ('Q4R_', 'STRIX_', 'LLAMA_', 'GGML_', 'TEST36_', 'GLIM_', 'ROCBLAS_', 'HIP_', 'HSA_', 'AMD_')
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(prefixes)}
    env['PATH'] = str(hip) + os.pathsep + env.get('PATH', '')
    env['ROCBLAS_TENSILE_LIBPATH'] = str(hip.parent / 'nonexistent-test-catalog')
    env['Q4R_GRAPH35'] = '1'
    return env


@contextlib.contextmanager
def environment(values):
    old = dict(os.environ)
    os.environ.clear()
    os.environ.update(values)
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(old)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hip', required=True, type=Path, help='installed HIP directory containing llama-server.exe')
    parser.add_argument('--out', required=True, type=Path, help='directory for synthetic logs and report.json')
    args = parser.parse_args()
    hip, out = args.hip.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    exe = hip / 'llama-server.exe'
    report = {'schema': 1, 'platform': sys.platform, 'checks': {},
              'gpu': 'NOT_RUN', 'real_models': 'NOT_RUN', 'studio': 'NOT_RUN',
              'isolated_dflash_execution': 'NOT_RUN'}
    failed = False

    def check(name, action):
        nonlocal failed
        stream = io.StringIO()
        try:
            with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
                detail = action()
            report['checks'][name] = {'status': 'PASS', 'detail': detail}
            print('PASS', name, flush=True)
        except Exception as exc:
            failed = True
            traceback.print_exc(file=stream)
            report['checks'][name] = {'status': 'FAIL', 'error': f'{type(exc).__name__}: {exc}'}
            print('FAIL', name, str(exc), stream.getvalue()[-2600:], flush=True)
        finally:
            (out / (name + '.log')).write_text(stream.getvalue(), encoding='utf-8')

    if os.name != 'nt' or not exe.is_file():
        report['checks']['prerequisites'] = {'status': 'FAIL', 'error':
            'Windows and --hip/llama-server.exe are required'}
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print('FAIL prerequisites: Windows and --hip/llama-server.exe are required', file=sys.stderr)
        return 1
    env = clean_environment(hip)
    with tempfile.TemporaryDirectory(prefix='test44-cpu-') as tmp:
        root = Path(tmp)

        def cli():
            outputs = {}
            for option, marker in (('--version', 'version:'), ('--help', '--model')):
                proc = subprocess.run([str(exe), option], cwd=root, env=env, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, timeout=60)
                log = proc.stdout.decode('utf-8', errors='replace')
                print(f'{option} exit={proc.returncode}\n{log}')
                if (proc.returncode or marker not in log or
                        'Q4R_TEST26_PROFILE schema=1 selected=auto-mtp graphs_off=0' not in log or
                        'Q4R_ROCBLAS_PATH schema=1 local=1 replaced=1' not in log):
                    raise RuntimeError(f'{option} failed or missing {marker}')
                outputs[option] = 'PASS'
            return outputs

        def profiles():
            profile = load('profile_probe44', ROOT / 'portable/profile_probe.py')
            result = profile.probe_native(exe, env, moe=True, runtime=True, pair=True,
                                          integer=True, lowbit=True, embedded=True)
            if len(result['cases']) != 50:
                raise RuntimeError(f"expected 50 native profile cases; got {len(result['cases'])}")
            print(json.dumps(result, indent=2))
            return {'case_count': len(result['cases']), 'state': result['state']}

        def synthetic():
            # The established modules use these imports and relative file paths.
            sys.path.insert(0, str(ROOT / 'verification/test36'))
            muse = load('muse_smoke44', ROOT / 'verification/test35/muse_smoke.py')
            pair = load('muse_pair44', ROOT / 'verification/test36/muse_pair.py')
            model = root / 'muse.gguf'
            muse.generate(model)
            pair.generate_draft(root / 'draft.gguf')
            with environment(env):
                # Two physical batch sizes exercise prefill and continuation.
                reference = muse.run(exe, model, 128, 0, 0)
                split = muse.run(exe, model, 32, 0, 0)
                if split != reference:
                    raise RuntimeError('CPU greedy output differs across physical batches')
                # Actual production admission must reject the tiny mismatched pair.
                pair.run(exe, root, True, False)
            return {'target_requests_per_batch': len(reference), 'ubatches': [128, 32],
                    'greedy_parity': 'PASS', 'incompatible_draft_rejected': 'PASS'}

        check('cli', cli)
        check('native_profile', profiles)
        try:
            check('synthetic_cpu', synthetic)
        finally:
            # Fixtures and prompts are generated in this process. Preserve their
            # server logs even when a test fails; never copy generated models.
            for log in root.glob('*.log'):
                shutil.copyfile(log, out / ('server-' + log.name))

    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
