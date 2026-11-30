_USAGE_TEXT_ = '\nbench_analyze2.py -- post-process the CSV streamed by PIDvsFUZZY_v4.ino\n\nUsage:\n    python3 bench_analyze2.py session.log\n    python3 bench_analyze2.py session1.log session2.log ...\n    python3 bench_analyze2.py --per-file session.log\n    python3 bench_analyze2.py --window 3.0 session.log   # override the sketch\'s\n\nCSV format of generation 4 (one row per camera frame):\n\n    t_ms,mode,n,pan_e,pan_ectl,pan_de,tilt_e,tilt_ectl,tilt_de,\n    pan_cmd,tilt_cmd,pan_du,tilt_du,lost,bias,axis\n\nColumns 1-14 are identical to the session-1..4 format; 15 (`bias`) and 16\n(`axis`) are new.  `lost` is the cumulative number of frames without a target\nblock since the last reset; a run that gains any is marked `drop` and kept out of\nthe medians, because its settle time measures re-acquisition, not control.\n\nTwo kinds of run are extracted:\n\nSTEP RUNS  -- a stretch of constant non-zero bias.  Metrics use the same\n              definitions as TrackingHarness.h, applied to the error channel of\n              the axis the bias was injected into:\n                  settle     first time |e| <= band and stays there\n                  band       min(20 px, step/2)\n                  settle5    same with a fixed 5 px band (comparable across steps)\n                  overshoot  max excursion past zero after the first crossing\n                  rise       first time |e| <= step/10\n                  ss|e|      mean |e| over the last 15 frames of the window\n                  iae        integral of |e| dt over the window\n              The window is the one the sketch reports ("stepwin=").\n\nRAMP RUNS  -- a stretch between "# RAMP start" and "# RAMP reverse": the bias is\n              moving at a constant px/s, i.e. the reference is moving.  The\n              steady-state e_ctrl during the ramp IS the velocity lag.  The first\n              35 % of the segment is discarded (onset), then the median signed\n              and absolute e_ctrl and the measured bias rate are reported.\n\nOutput: one row per run, medians per (mode, axis, step, tuning), ramp lag per\n(mode, axis, rate), the on-board MOVE lines as a cross-check, and the dropout /\nnon-convergence warnings.\n'
import argparse
import re
import statistics
import sys
BIAS_MIN = 5.0
GAP_SPLIT_MS = 500
SOLID = {}
CONV_FRACTION = 0.25
CONV_FLOOR_PX = 5.0
RAMP_SKIP = 0.35
MODE_NAME = {1: 'PID', 2: 'FLC v1', 3: 'FLC v2', 4: 'FLC v3', 5: 'PID+I', 6: 'PID+frac'}
BANNER = 'Pixy2 PID vs FLC bench harness'
RE_PID = re.compile('# PID gains: P=(\\d+) D=(\\d+)(?:  pan P=\\d+ D=\\d+ I=(\\d+) F=(\\d+))?')
RE_FLC = re.compile('# FLC tuning: K1=([0-9.]+) D=([0-9.]+) Ki=([0-9.]+) Da=([0-9.]+)')
RE_DMAX = re.compile('dMax=([0-9.]+)')
RE_WIN = re.compile('# step window = (\\d+) ms')
RE_WINS = re.compile('stepwin=(\\d+) ms')
RE_AXIS = re.compile('# bias axis = (\\w+)')
RE_RSTART = re.compile('# RAMP start axis=(\\w+) rate=([0-9.]+)')
RE_STEPSTART = re.compile('# step: (tilt|pan) e_ctrl -> [0-9]+ px')
RE_MOVE = re.compile('# MOVE (tilt|pan): frames=(\\d+) meanLag=([0-9.]+)px maxLag=(\\d+)px')
RE_LIGHT = re.compile('NOTE light (tilt|pan) (step|ramp)=([0-9.]+) offset=([+-]?[0-9.]+) noise_p90=([0-9.]+) abs_p90=([0-9.]+) n=(\\d+)')
LIGHTS = {}

def read_log(path):
    with open(path, 'r', errors='replace') as f:
        lines = f.readlines()
    start = 0
    for i, line in enumerate(lines):
        if BANNER in line:
            start = i + 1
    rows = []
    ramps = []
    moves = []
    lights = []
    k1 = dg = ki = da = dmax = None
    pidp = pidd = pid_i = pid_frac = None
    win = 3000
    axis_txt = 'tilt'
    last_t = -1
    last_mode = None
    ramp = None
    in_ramp = False
    runid = None
    runseq = 0
    for line in lines[start:]:
        s = line.strip()
        if not s:
            continue
        if s.startswith('#'):
            m = RE_PID.search(s)
            if m:
                pidp, pidd = (int(m.group(1)), int(m.group(2)))
                pid_i = int(m.group(3)) if m.group(3) is not None else 0
                pid_frac = int(m.group(4)) if m.group(4) is not None else 0
                continue
            m = RE_FLC.search(s)
            if m:
                k1, dg, ki, da = (float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)))
                m2 = RE_DMAX.search(s)
                if m2:
                    dmax = float(m2.group(1))
                continue
            m = RE_WIN.search(s) or RE_WINS.search(s)
            if m:
                win = int(m.group(1))
                continue
            m = RE_AXIS.search(s)
            if m:
                axis_txt = m.group(1)
                continue
            m = RE_RSTART.search(s)
            if m:
                ramp = {'file': path, 'mode': last_mode, 'axis': m.group(1), 'rate_declared': float(m.group(2)), 'rows': [], 'pidp': pidp, 'pidd': pidd, 'pid_i': pid_i, 'pid_frac': pid_frac, 'k1': k1, 'dg': dg, 'ki': ki, 'dmax': dmax}
                ramps.append(ramp)
                in_ramp = True
                continue
            if s.startswith('# RAMP reverse'):
                ramp = None
                continue
            if s.startswith('# RAMP end'):
                in_ramp = False
                ramp = None
                continue
            m = RE_STEPSTART.search(s)
            if m:
                runseq += 1
                runid = runseq
                continue
            if s.startswith('# bias cleared'):
                runid = None
                continue
            m = RE_LIGHT.search(s)
            if m:
                lights.append({'t': last_t, 'axis': m.group(1), 'kind': m.group(2), 'size': float(m.group(3)), 'offset': float(m.group(4)), 'jit': float(m.group(5)), 'abs_p90': float(m.group(6)), 'n': int(m.group(7))})
                continue
            m = RE_MOVE.search(s)
            if m:
                moves.append({'file': path, 'mode': last_mode, 'axis': m.group(1), 'frames': int(m.group(2)), 'meanLag': float(m.group(3)), 'maxLag': int(m.group(4)), 'pidp': pidp, 'pidd': pidd, 'pid_i': pid_i, 'pid_frac': pid_frac, 'k1': k1, 'dg': dg, 'ki': ki, 'dmax': dmax})
                continue
            continue
        parts = s.split(',')
        if len(parts) < 13:
            continue
        try:
            r = {'t': int(parts[0]), 'mode': int(parts[1]), 'pan_e': int(parts[3]), 'pan_ectl': int(parts[4]), 'tilt_e': int(parts[6]), 'tilt_ectl': int(parts[7]), 'du': int(parts[12]), 'lost': int(parts[13]) if len(parts) > 13 else None, 'bias': int(parts[14]) if len(parts) > 14 else None, 'axis': int(parts[15]) if len(parts) > 15 else None, 'k1': k1, 'dg': dg, 'ki': ki, 'dmax': dmax, 'pidp': pidp, 'pidd': pidd, 'pid_i': pid_i, 'pid_frac': pid_frac, 'win': win, 'file': path, 'ramp': in_ramp, 'runid': runid}
        except ValueError:
            continue
        if r['t'] < last_t:
            continue
        last_t = r['t']
        if r['bias'] is None:
            r['bias'] = r['tilt_ectl'] - r['tilt_e']
        if r['axis'] is None:
            r['axis'] = 1 if abs(r['bias']) >= BIAS_MIN else 1
        last_mode = r['mode']
        if ramp is not None:
            ramp['mode'] = r['mode']
            ramp['rows'].append(r)
        rows.append(r)
    LIGHTS[path] = lights
    return (rows, ramps, moves)

def metrics(samples, step, window_ms):
    if not samples:
        return None
    sg = 1 if step > 0 else -1
    band = min(20, abs(step) // 2)
    t0 = samples[0]['t']
    settle = -1
    settle5 = -1
    crossed = False
    min_norm = 0
    rise = -1
    iae = 0.0
    prev_t = None
    for s in samples:
        rel = s['t'] - t0
        if rel > window_ms:
            break
        if prev_t is not None:
            iae += abs(s['e']) * (s['t'] - prev_t) / 1000.0
        prev_t = s['t']
        v = s['e'] * sg
        if rise < 0 and abs(v) <= abs(step) / 10.0:
            rise = rel
        if v <= 0:
            crossed = True
        if crossed and v < min_norm:
            min_norm = v
        if abs(v) > band:
            settle = -1
        elif settle < 0:
            settle = rel
        if abs(s['e']) > 5:
            settle5 = -1
        elif settle5 < 0:
            settle5 = rel
    tail = [abs(s['e']) for s in samples if s['t'] - t0 <= window_ms]
    n_tail = max(1, min(len(tail), 15))
    ss = sum(tail[-n_tail:]) / n_tail
    conv = ss <= max(CONV_FLOOR_PX, CONV_FRACTION * abs(step))
    return {'settle': settle, 'settle5': settle5, 'overshoot': -min_norm if crossed else 0, 'rise': rise, 'ss': ss, 'iae': iae, 'conv': conv, 'n': len(tail), 'du': statistics.median([s['du'] for s in samples])}

def add_e(rows):
    for r in rows:
        r['e'] = r['pan_ectl'] if r['axis'] == 0 else r['tilt_ectl']

def split_runs(rows):
    runs = []
    cur = None

    def close():
        nonlocal cur
        if cur:
            runs.append(cur)
            cur = None
    for r in rows:
        if r['ramp']:
            close()
            continue
        rid = r.get('runid')
        if rid is None:
            if abs(r['bias']) < BIAS_MIN:
                close()
                continue
            key = (r['file'], r['mode'], r['axis'], r['k1'], r['dg'], r['ki'], r['dmax'], r['win'], r['pidp'], r['pidd'])
            split = cur is None or cur['key'] != key or r['bias'] != cur['bias'] or (r['t'] - cur['samples'][-1]['t'] > GAP_SPLIT_MS)
        else:
            key = (r['file'], 'run%d' % rid)
            split = cur is None or cur['key'] != key or r['t'] - cur['samples'][-1]['t'] > GAP_SPLIT_MS
        if split:
            close()
            cur = {'key': key, 'file': r['file'], 'mode': r['mode'], 'axis': r['axis'], 'bias': 0, 'win': r['win'], 'k1': r['k1'], 'dg': r['dg'], 'ki': r['ki'], 'dmax': r['dmax'], 'pidp': r['pidp'], 'pidd': r['pidd'], 'pid_i': r.get('pid_i'), 'pid_frac': r.get('pid_frac'), 'samples': []}
        if abs(r['bias']) > abs(cur['bias']):
            cur['bias'] = r['bias']
        cur['samples'].append(r)
    close()
    used = set()
    for run in runs:
        ls = LIGHTS.get(run['file'], [])
        if not ls:
            continue
        last = run['samples'][-1]['t']
        for L in ls:
            want = 'tilt' if run['axis'] == 1 else 'pan'
            if id(L) in used or L['axis'] != want:
                continue
            if last - 50 <= L['t'] <= last + 2000:
                run['light'] = L
                used.add(id(L))
                break
    keep, frag, short = ([], 0, 0)
    for run in runs:
        bracketed = str(run['key'][1]).startswith('run')
        need = max(20, int(0.7 * (run['win'] / 1000.0) * 62))
        if len(run['samples']) < need:
            if len(run['samples']) < 20:
                frag += 1
                continue
            if not bracketed:
                frag += 1
                continue
            short += 1
        keep.append(run)
    SOLID['dropped_fragments'] = frag
    SOLID['short_runs'] = short
    return keep

def finite(xs):
    return [x for x in xs if x is not None and x >= 0]

def q(xs, p):
    if len(xs) < 2:
        return None
    return statistics.quantiles(xs, n=100, method='inclusive')[int(p) - 1]

def tune_str(d):
    bits = []
    if d.get('mode') == 1:
        if d.get('pidp') is not None:
            bits.append('P=%d D=%d' % (d['pidp'], d['pidd']))
    elif d.get('mode') in (3, 4):
        if d.get('k1') is not None:
            bits.append('K1=%.3f D=%.3f' % (d['k1'], d['dg']))
        if d.get('mode') == 4 and d.get('ki'):
            bits.append('Ki=%.4f' % d['ki'])
        if d.get('dmax') and d.get('mode') in (2, 3, 4):
            bits.append('dMax=%.0f' % d['dmax'])
    return ' '.join(bits)

def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('logs', nargs='*')
    ap.add_argument('--window', type=float, default=None, help='override the step window in seconds')
    ap.add_argument('--per-file', action='store_true', help='also print medians per log file (multi-session view)')
    args = ap.parse_args(argv)
    if not args.logs:
        print(_USAGE_TEXT_)
        return 1
    rows = []
    ramps = []
    moves = []
    for path in args.logs:
        r, rp, mv = read_log(path)
        rows.extend(r)
        ramps.extend(rp)
        moves.extend(mv)
    if not rows:
        print('no CSV data rows found.')
        print('The sketch only prints a CSV row when it sees a block of the')
        print('target signature, so an empty log means the camera is not')
        print("tracking anything.  Reconnect and press 'd'.")
        return 1
    if args.window:
        for r in rows:
            r['win'] = int(args.window * 1000)
    add_e(rows)
    runs = split_runs(rows)
    if runs and (SOLID.get('dropped_fragments') or SOLID.get('short_runs')):
        print('# %d runs kept; %d empty fragments ignored, %d truncated runs kept and flagged' % (len(runs), SOLID.get('dropped_fragments', 0), SOLID.get('short_runs', 0)))
    if not runs:
        print('no step runs found (no non-zero bias in the data)')
    else:
        print(f"{'#':>3} {'file':<12} {'mode':<7} {'axis':<5} {'step':>5} {'n':>4} {'settle':>8} {'s5':>7} {'overshoot':>10} {'rise':>7} {'ss|e|':>7} {'iae':>7} {'du_us':>6} {'conv':>4} {'drop':>4}  tuning")
        print('-' * 118)
        results = []
        for i, run in enumerate(runs, 1):
            m = metrics(run['samples'], run['bias'], run['win'])
            if m is None:
                continue
            lost = [s['lost'] for s in run['samples'] if s['lost'] is not None]
            drop = max(lost) - min(lost) if lost else 0
            results.append((run, m, drop))
            settle = f"{m['settle']}ms" if m['settle'] >= 0 else 'n/a'
            s5 = f"{m['settle5']}ms" if m['settle5'] >= 0 else 'n/a'
            rise = f"{m['rise']}ms" if m['rise'] >= 0 else 'n/a'
            print(f"{i:>3} {run['key'][0].split('/')[-1][:12]:<12} {MODE_NAME.get(run['mode'], run['mode']):<7} {('pan' if run['axis'] == 0 else 'tilt'):<5} {run['bias']:>5} {m['n']:>4} {settle:>8} {s5:>7} {m['overshoot']:>9.1f}px {rise:>7} {m['ss']:>6.1f}px {m['iae']:>7.1f} {m['du']:>6} {('ok' if m['conv'] else 'NO'):>4} {drop:>4}  {tune_str(run)}")
        print()
        print('=== median per (mode, axis, step, tuning) ===')
        print('medians use converged runs with NO dropped frames (drop = 0);')
        print('a dropped-frame run measures re-acquisition, not control.')
        print('s5 = settle to a fixed 5 px band; iae = integral of |e| dt;')
        print('iae[q1-q3] is the interquartile range of the surviving runs.')
        print(f"{'mode':<7} {'axis':<5} {'step':>5} {'runs':>5} {'ok':>4} {'settle':>9} {'s5':>7} {'overshoot':>10} {'rise':>8} {'ss|e|':>7} {'iae':>6} {'iae[q1-q3]':>14}  tuning")
        print('-' * 120)
        groups = {}
        for run, m, drop in results:
            gk = (run['mode'], run['axis'], abs(run['bias']), run['k1'], run['dg'], run['ki'], run['dmax'], run['pidp'], run['pidd'])
            groups.setdefault(gk, []).append((m, drop))
        for (mode, axis, step, k1, dg, ki, dmax, pidp, pidd), pairs in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2], kv[0][7] or 0, kv[0][8] or 0, kv[0][3] or 0, kv[0][4] or 0, kv[0][5] or 0, kv[0][6] or 0)):
            ms = [m for m, drop in pairs if m['conv'] and drop == 0]
            nok = len(ms)
            clean = bool(ms)
            if not clean:
                ms = [m for m, _ in pairs]
            settled = finite([m['settle'] for m in ms])
            settled5 = finite([m['settle5'] for m in ms])
            rises = finite([m['rise'] for m in ms])
            iaes = [m['iae'] for m in ms]
            iq1, iq3 = (q(iaes, 25), q(iaes, 75))
            iqr = '%.1f-%.1f' % (iq1, iq3) if iq1 is not None else 'n/a'
            print(f"{MODE_NAME.get(mode, mode):<7} {('pan' if axis == 0 else 'tilt'):<5} {step:>5} {len(pairs):>5} {nok:>4} {('%.0fms' % statistics.median(settled) if settled else 'n/a'):>9} {('%.0fms' % statistics.median(settled5) if settled5 else 'n/a'):>7} {statistics.median([m['overshoot'] for m in ms]):>9.1f}px {('%.0fms' % statistics.median(rises) if rises else 'n/a'):>8} {statistics.median([m['ss'] for m in ms]):>6.1f}px {statistics.median(iaes):>6.1f} {iqr:>14}  {tune_str({'mode': mode, 'k1': k1, 'dg': dg, 'ki': ki, 'dmax': dmax, 'pidp': pidp, 'pidd': pidd})}{('' if clean else '   (no clean run: all runs)')}")
        bad = [(MODE_NAME.get(mode, mode), 'pan' if axis == 0 else 'tilt', step) for (mode, axis, step, *_rest), pairs in groups.items() if not any((m['conv'] for m, _ in pairs))]
        if bad:
            print()
            print('NO run converged for: ' + ', '.join((f'{n} {a} @ {s}px' for n, a, s in sorted(bad))))
            print('A residual this large means the loop did not close.  Check the')
            print("sign self-test ('# selftest PASS') and pidchk before reading these.")
        dropped = [(run, drop) for run, _, drop in results if drop]
        if dropped:
            print()
            print('%d/%d runs dropped frames (total %d).  Excluded from the medians:' % (len(dropped), len(results), sum((d for _, d in dropped))))
            print('a dropout re-centres/re-acquires and is not a control result.')
        if args.per_file and len(args.logs) > 1:
            print()
            print('=== per-file medians (multi-session reproducibility) ===')
            print(f"{'file':<16} {'mode':<7} {'axis':<5} {'step':>5} {'runs':>5} {'settle':>9} {'overshoot':>10} {'ss|e|':>7} {'iae':>6}")
            print('-' * 84)
            fg = {}
            for run, m, drop in results:
                if not (m['conv'] and drop == 0):
                    continue
                gk = (run['key'][0].split('/')[-1], run['mode'], run['axis'], abs(run['bias']))
                fg.setdefault(gk, []).append(m)
            for (fn, mode, axis, step), ms in sorted(fg.items()):
                settled = finite([m['settle'] for m in ms])
                print(f"{fn[:16]:<16} {MODE_NAME.get(mode, mode):<7} {('pan' if axis == 0 else 'tilt'):<5} {step:>5} {len(ms):>5} {('%.0fms' % statistics.median(settled) if settled else 'n/a'):>9} {statistics.median([m['overshoot'] for m in ms]):>9.1f}px {statistics.median([m['ss'] for m in ms]):>6.1f}px {statistics.median([m['iae'] for m in ms]):>6.1f}")
    if ramps:
        print()
        print('=== moving-target ramp: steady-state velocity lag ===')
        print('the bias moves at a constant px/s; e_ctrl during the ramp is the')
        print('lag.  The first %.0f %% of each leg is discarded (onset).' % (100 * RAMP_SKIP))
        print(f"{'file':<16} {'mode':<7} {'axis':<5} {'rate':>7} {'n':>4} {'lag':>7} {'|lag|':>7} {'max|lag|':>9}")
        print('-' * 68)
        by_ramp = {}
        for seg in ramps:
            rs = seg['rows']
            if len(rs) < 20:
                continue
            t0, t1 = (rs[0]['t'], rs[-1]['t'])
            col = 'pan_ectl' if seg['axis'] == 'pan' else 'tilt_ectl'
            use = [r for r in rs if r['t'] >= t0 + RAMP_SKIP * (t1 - t0)]
            if len(use) < 10:
                continue
            bcol = 'bias'
            db = use[-1][bcol] - use[0][bcol]
            dt = (use[-1]['t'] - use[0]['t']) / 1000.0
            if dt <= 0:
                continue
            rate = db / dt
            lags = [r[col] for r in use]
            med = statistics.median(lags)
            amed = statistics.median([abs(x) for x in lags])
            amax = max((abs(x) for x in lags))
            key = (seg['file'].split('/')[-1], seg['mode'], seg['axis'], round(abs(rate)))
            by_ramp.setdefault(key, []).append((med, amed, amax, len(use)))
            print(f"{key[0][:16]:<16} {MODE_NAME.get(seg['mode'], seg['mode']):<7} {seg['axis']:<5} {rate:>6.1f} {len(use):>4} {med:>6.1f} {amed:>7.1f} {amax:>9.1f}")
        print()
        print('=== ramp medians per (mode, axis, rate) ===')
        print(f"{'mode':<7} {'axis':<5} {'rate':>7} {'legs':>5} {'lag':>7} {'|lag|':>7} {'max|lag|':>9}")
        print('-' * 52)
        for (fn, mode, axis, rate), vals in sorted(by_ramp.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][3])):
            med = statistics.median([v[0] for v in vals])
            amed = statistics.median([v[1] for v in vals])
            amax = max((v[2] for v in vals))
            print(f'{MODE_NAME.get(mode, mode):<7} {axis:<5} {rate:>7} {len(vals):>5} {med:>6.1f} {amed:>7.1f} {amax:>9.1f}')
        print()
        print('A |lag| that grows with the rate is the signature of finite loop')
        print('gain; a rate-independent offset is a steady-state error the')
        print('integral term is supposed to remove.  Compare the two columns.')
    if moves:
        print()
        print('=== on-board MOVE window (up leg, after the warm-up) ===')
        print(f"{'file':<16} {'mode':<7} {'axis':<5} {'frames':>7} {'meanLag':>8} {'maxLag':>7}  tuning")
        print('-' * 78)
        for mv in moves:
            print(f"{mv['file'].split('/')[-1][:16]:<16} {MODE_NAME.get(mv['mode'], '?'):<7} {mv['axis']:<5} {mv['frames']:>7} {mv['meanLag']:>7.1f}px {mv['maxLag']:>6}px  {tune_str({'mode': 1 if mv['pidp'] else 4, 'pidp': mv['pidp'], 'pidd': mv['pidd'], 'k1': mv['k1'], 'dg': mv['dg'], 'ki': mv['ki'], 'dmax': mv.get('dmax')})}")
        print()
        print("This is the sketch's own average over the ramp, reported as a")
        print('cross-check on the CSV-derived lag above; the two should agree.')
    return 0
if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
