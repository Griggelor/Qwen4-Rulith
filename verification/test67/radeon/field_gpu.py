"""One private Test67 server log. Output contains fixed labels and numeric aggregates only.

Check means per-call diagnostic comparisons. Fast/Prefill retain enqueue evidence
which may include graph capture. No marker alone certifies end-to-end equivalence.
"""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from report_experts67 import PROBES

ROUTES = {"qkv": "P1", "paired": "P2", "w1": "E1", "w2": "E2"}
PATHS = ("P1", "P2", "E1", "E2", "head", "GDP", "index_single", "index_split")
PROFILES = ("Check", "Fast", "Prefill", "Control", "Parallel", "Shortlist", "Shadow")
MARK = re.compile(r'\bQ4R_(RADEON67|RADEON67_SKIP|INHERITED67|OVERRIDE67|TRIAL67|HEAD67|E67|P1_67|P2_67|GDP67|INDEX67|CHECK67|PP67|PP_TIME67|END55|END64)\s+(.*)')
ANSI = re.compile(r'\x1b\[[0-9;]*m')
TASK = re.compile(r'\btask\s+(\d{1,15})\s*\|')
TIME = re.compile(r'\b(prompt eval|eval|total) time\s*=\s*(\d{1,12}(?:\.\d{1,6})?) ms\s*/\s*(\d{1,10}) tokens\b')
RATE = re.compile(r',\s*(\d{1,12}(?:\.\d{1,6})?) tokens per second\)')
NUM = re.compile(r'[0-9]{1,20}')


def require(ok):
    if not ok:
        raise ValueError("invalid counters")


def timing(pending, row, line):
    name, ms, tokens = row.groups()
    require(name not in pending)
    n = int(tokens)
    if name != "total":
        # Test67 server-common.h n_gen_steps() excludes the initial prompt draw.
        n = n if name == "prompt eval" else max(0, n-1)
        rate = RATE.search(line, row.end())
        require(rate is not None)
        # Compare printed, rounded quantities with an allowance of 0.005 each.
        require(abs(float(rate[1])*float(ms)-1000*n) <= .0051*(float(ms)+float(rate[1])+1))
    pending[name] = (float(ms), int(tokens))


def summarize(lines):
    starts = defaultdict(Counter)
    compared = defaultdict(Counter)
    requested_checks = defaultdict(set)
    notices, invalid, fallback = Counter(), Counter(), Counter()
    plans, modes = Counter(), Counter()
    profiles = []
    pending = defaultdict(dict)
    skipped = Counter()
    records = []
    for line in lines:
        line = ANSI.sub('', line)
        if 'GGML_ABORT' in line or 'GGML_ASSERT' in line or 'HIP error:' in line:
            invalid['backend_error'] += 1
        marker = MARK.search(line)
        if not marker:
            row = TIME.search(line)
            if row:
                task = TASK.search(line)
                if not task:
                    skipped["unbound_timer"] += 1
                    continue
                rec = pending[task[1]]
                try:
                    timing(rec, row, line)
                except ValueError:
                    rec["invalid"] = True
            continue
        tag, body = marker.groups()
        fields = re.findall(r'\b(\w+)=(\S+)', body)
        kv = dict(fields)

        def number(name, lo=0, hi=2**40):
            require(NUM.fullmatch(kv[name]))
            value = int(kv[name])
            require(lo <= value <= hi)
            return value

        def bit(key):
            return number(key, 0, 1)

        def dispatch(name, size, check):
            starts[name][size] += 1
            if check:
                requested_checks[name].add(size)

        try:
            require(len(fields) == len(kv))
            if tag == 'RADEON67':
                profile = kv.get("profile", kv.get("Profile"))
                require(profile in PROFILES)
                profiles.append(profile)
                if len(profiles) > 1:
                    invalid['multiple_launches'] += 1
                if 'requested' in kv:
                    if not bit('requested'):
                        invalid['profile_overridden'] += 1
                    if bit('graphs_off') != (profile in ('Check','Parallel','Shadow','Shortlist')):
                        invalid['unexpected_graph_mode'] += 1
                    if bit('costs_present'):
                        notices['costs_present'] += 1
                    notices['launcher_settings'] += 1
            elif tag in ('INHERITED67','OVERRIDE67','RADEON67_SKIP'):
                notices[tag] += 1
            elif tag == 'TRIAL67':
                require(kv['requested'] == 'check' and kv['graphs'] == 'off')
                notices['server_check_profile'] += 1
            elif tag in ('E67', 'P1_67', 'P2_67', 'CHECK67'):
                route = {'P1_67': 'qkv', 'P2_67': 'paired'}.get(tag, kv.get('route'))
                path = ROUTES[route]
                rows = number('rows', 2, 2048)
                require((path in ('E1', 'E2') and rows <= 4) or
                        (path == 'P1' and rows in (512, 1024, 2048)) or (path == 'P2' and rows >= 17))
                if tag == 'CHECK67':
                    require(number('values') == rows * PROBES[route])
                    if bit('equal'):
                        compared[path][rows] += 1
                    else:
                        invalid[path+'_mismatch'] += 1
                else:
                    require(bit('enqueue') == 1)
                    if tag == 'E67':
                        require(path in ('E1','E2') and number('slots') == rows*10 and 10 <= number('stride') <= 512)
                    if path == 'P1':
                        require(number('grids') == 1 and number('tile') == 128)
                    if path == 'P2':
                        require(number('pitch') == 64)
                    dispatch(path, rows, bit('check'))
            elif tag == 'HEAD67':
                if 'fallback' in kv:
                    require(bit('fallback'))
                    fallback['head'] += 1
                elif 'packed' in kv:
                    require(bit('packed'))
                    notices['head_packed'] += 1
                elif 'enqueued' in kv:
                    mode = number('mode', 1, 4)
                    require(bit('enqueued') and number('rows') == 262144 and bit('native_draw'))
                    require(number('candidates') == (2048 if mode >= 3 else 262144))
                    dispatch('head', number('candidates'), mode in (2,3))
                    modes['head_mode_'+str(mode)] += 1
                elif 'check' in kv:
                    require(bit('check'))
                    if number('mismatches'):
                        invalid['head_mismatch'] += 1
                    else:
                        compared['head'][2048 if bit('sparse') else 262144] += 1
                    if not bit('winner'):
                        notices['head_missed_maximum'] += 1
                else:
                    invalid['head_error'] += 1
            elif tag in ('INDEX67', 'GDP67'):
                if 'mismatch' in kv:
                    require(bit('mismatch'))
                    invalid[tag+'_mismatch'] += 1
                    if bit('reference'):
                        fallback[tag] += 1
                    continue
                if tag == 'GDP67':
                    path = 'GDP'
                    rows = number('rows', 1, 4)
                    require(number('quantizations') == 1 and kv['offsets'] == '0,3072,12288' and number('stride') == 16896)
                    modes['gdp_parallel' if bit('parallel') else 'gdp_serial'] += 1
                else:
                    n, rows = number('cols',65536,262144), number('rows',1,2048)
                    parts = number('parts',1,2)
                    require(parts == 1+(n>131072) and number('candidate_bytes') == (parts-1)*16384*rows)
                    path = 'index_single' if parts == 1 else 'index_split'
                    if bit('filter'):
                        modes[path+'_filtered'] += 1
                dispatch(path, rows, bit('checked'))
                if bit('checked'):
                    # Reported after synchronized comparison, once per shape class.
                    compared[path][rows] += 1
            elif tag == 'PP67':
                rest = number('remain', 2049, 4095)
                plan = number('plan', rest-2048, 2048)
                chosen = number('actual_limit', rest-2048, 2048)
                safe, profile = bit('safe'), bit('profile')
                require(chosen in (plan,2048) and (plan==2048 or (safe and profile)))
                plans['observed'] += 1
                plans['no_profile'] += 1-profile
                plans['blocked'] += 1-safe
                plans['proposed_change'] += int(plan < 2048)
                plans['changed_limit'] += int(chosen < 2048)
            elif tag == 'PP_TIME67':
                notices['synchronized_pp_timer'] += 1
            elif tag == 'END64':
                if bit('truncated') or bit('cancelled'):
                    pending[str(number('req'))]['invalid'] = True
            elif tag == 'END55':
                task = TASK.search(line)
                if not task:
                    skipped['unbound_end'] += 1
                    continue
                rec = pending.pop(task[1], {})
                if bit('cancelled') or bit('replay') or number('restores') or rec.get('invalid'):
                    skipped['interrupted_or_invalid'] += 1
                    continue
                if not {'prompt eval','eval','total'} <= rec.keys():
                    skipped['incomplete'] += 1
                    continue
                pp, n = rec['prompt eval']
                tg, gen = rec['eval']
                total, count = rec['total']
                require(number('gen') == gen and count == n+gen and abs(total-pp-tg)<.016)
                if pp <= 0 or tg <= 0 or n == 0 or gen <= 1:
                    skipped['empty_phase'] += 1
                    continue
                records.append((n, pp, gen-1, tg))
        except (KeyError, ValueError, OverflowError):
            invalid['invalid_'+tag] += 1

    if pending:
        skipped['missing_end'] += len(pending)
    launcher = profiles[0] if profiles else 'Unmarked'
    check = launcher == 'Check' or bool(notices['server_check_profile'])
    if launcher in ('Fast','Prefill','Control') and (check or any(compared.values())):
        invalid['comparisons_in_timing_run'] += 1
    if launcher in ('Control','Prefill'):
        for path in (PATHS if launcher=='Control' else PATHS[2:]):
            if starts[path] or compared[path]:
                invalid['unexpected_'+path] += 1
    relevant = () if launcher=='Control' else PATHS[:2] if launcher == 'Prefill' else PATHS
    coverage = {}
    for path in PATHS:
        sent, done = starts[path], compared[path]
        missing = (set(sent) if check else requested_checks[path]) - set(done)
        coverage[path] = dict(start_markers=sum(sent.values()), start_shapes=sorted(sent),
                             equal_markers=sum(done.values()), equal_shapes=sorted(done),
                             missing_check_shapes=sorted(missing))
    unopened = [p for p in relevant if not starts[p]]
    unchecked = [p for p in relevant if not compared[p] or coverage[p]['missing_check_shapes']]
    if records:
        n, pp, steps, tg = map(sum, zip(*records))
        rates = dict(requests=len(records), processed=n, pp_ms=round(pp,3),
                     pp_tps=round(1000*n/pp,3), decode_steps=steps,
                     tg_ms=round(tg,3), tg_tps=round(1000*steps/tg,3))
    else:
        rates = None
    diagnostic = launcher=='Shadow' or check or any(compared.values()) or bool(notices['synchronized_pp_timer']) or any(requested_checks.values())
    if invalid:
        rates = None
    return dict(profile=launcher, paths=coverage, no_start_marker=unopened,
                no_complete_comparison=unchecked, modes=dict(modes), p3=dict(plans),
                notices=dict(notices), fallbacks=dict(fallback), invalid=dict(invalid),
                server_timings=rates, excluded=dict(skipped), diagnostic_only=diagnostic,
                device_qualification='NOT_ESTABLISHED')


if __name__ == '__main__':
    if len(sys.argv)!=2:
        sys.exit('Usage: python field_gpu.py LOG')
    try:
        with Path(sys.argv[1]).open(encoding='utf-8-sig',errors='replace') as f:
            report = summarize(f)
    except OSError:
        sys.exit('BLOCKED: unreadable log')
    print(json.dumps(report,indent=2,sort_keys=True))
    if report['invalid'] or (not report['server_timings'] and not any(
            x['start_markers'] or x['equal_markers'] for x in report['paths'].values())):
        sys.exit(1)
