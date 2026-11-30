import collections
import itertools
import os
import statistics
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_analyze3 as B
LOGS = os.environ.get('PIXY_LOGS') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs')
WIN_MS = 3000
TRANSIENT_MS = 300
MODE_NAME = {1: 'PID', 2: 'FLC_v1', 3: 'FLC_v2', 4: 'FLC_v3', 5: 'PID_I', 6: 'PID_FRAC'}

def mwu_exact(a, b):
    n1, n2 = (len(a), len(b))
    if n1 == 0 or n2 == 0:
        return (None, None)
    obs = sum(((x > y) + 0.5 * (x == y) for x in a for y in b))
    allv = sorted(a + b)
    r = list(range(1, len(allv) + 1))
    i = 0
    while i < len(allv):
        j = i
        while j + 1 < len(allv) and allv[j + 1] == allv[i]:
            j += 1
        avg = (r[i] + r[j]) / 2.0
        for k in range(i, j + 1):
            r[k] = avg
        i = j + 1
    sums = [sum((r[k] for k in comb)) for comb in itertools.combinations(range(len(allv)), n1)]
    target = obs + n1 * (n1 + 1) / 2.0
    tot = len(sums)
    hi = sum((1 for s in sums if s >= target - 1e-09))
    lo = sum((1 for s in sums if s <= target + 1e-09))
    p = min(1.0, 2 * min(hi, lo) / tot)
    return (obs, p)

def iae_window(samples, ms):
    t0 = samples[0]['t']
    tot = 0.0
    prev = None
    for s in samples:
        if s['t'] - t0 > ms:
            break
        if prev is not None:
            tot += abs(s['e']) * (s['t'] - prev['t']) / 1000.0
        prev = s
    return tot

def cell_key(run):
    return (run['mode'], run['axis'], abs(run['bias']), run['pidp'], run['pidd'], run.get('pid_i'), run.get('pid_frac'), run['k1'], run['dg'], run['ki'], run['dmax'])

def tune_of(run):
    if run['mode'] in (1, 5, 6):
        s = 'P=%s D=%s' % (run['pidp'], run['pidd'])
        if run['mode'] == 5:
            s += ' I=%s' % run.get('pid_i')
        if run['mode'] == 6:
            s += ' frac=1'
        return s
    if run['mode'] == 2:
        return 'shipped'
    s = 'K1=%s D=%s' % (run['k1'], run['dg'])
    if run['mode'] == 4:
        s += ' Ki=%s' % run['ki']
    s += ' dMax=%s' % run['dmax']
    return s

def load(path):
    rows, ramps, moves = B.read_log(path)
    B.add_e(rows)
    runs = B.split_runs(rows)
    out = []
    for run in runs:
        m = B.metrics(run['samples'], run['bias'], WIN_MS)
        if m is None:
            continue
        lost = [s['lost'] for s in run['samples'] if s['lost'] is not None]
        drop = max(lost) - min(lost) if lost else 0
        m['trans'] = iae_window(run['samples'], TRANSIENT_MS)
        m['drop'] = drop
        m['run'] = run
        out.append(m)
    return (out, ramps)

def q(xs, p):
    if len(xs) < 2:
        return None
    return statistics.quantiles(xs, n=100, method='inclusive')[int(p) - 1]

def describe(vals):
    if not vals:
        return None
    d = {'n': len(vals), 'med': statistics.median(vals)}
    if len(vals) > 1:
        d['q1'] = q(vals, 25)
        d['q3'] = q(vals, 75)
        d['lo'] = min(vals)
        d['hi'] = max(vals)
        d['cv'] = statistics.pstdev(vals) / statistics.mean(vals) * 100 if statistics.mean(vals) else float('nan')
    return d

def fmt(d, prec=1):
    if d is None:
        return 'n/a'
    if d['n'] == 1:
        return '%.1f' % d['med']
    return '%.1f [%.1f to %.1f] (%.1f to %.1f)' % (d['med'], d['q1'], d['q3'], d['lo'], d['hi'])

def main():
    files = sys.argv[1:] or ['s7_steps_A.log', 's7_steps_B.log']
    allr = {}
    for f in files:
        path = os.path.join(LOGS, f)
        if not os.path.exists(path):
            print('missing', path)
            continue
        runs, ramps = load(path)
        allr[f] = runs
        print('loaded %s: %d runs' % (f, len(runs)))
    print()
    print('=== per cell: mode, tuning, step ===')
    cells = collections.defaultdict(list)
    for f, runs in allr.items():
        for m in runs:
            cells[(f,) + cell_key(m['run'])].append(m)
    hdr = ('file', 'mode', 'axis', 'step', 'tuning', 'n', 'ok', 'IAE', 'trans', 'over', 's5', 'rest')
    for key in sorted(cells, key=lambda k: (k[0], k[1], k[3], str(k[4:]))):
        ms = cells[key]
        clean = [m for m in ms if m['conv'] and m['drop'] == 0]
        use = clean if clean else ms
        iae = describe([m['iae'] for m in use])
        tr = describe([m['trans'] for m in use])
        ov = describe([m['overshoot'] for m in use])
        s5 = describe([m['settle5'] for m in use if m['settle5'] >= 0])
        ss = describe([m['ss'] for m in use])
        f, mode, axis, step = (key[0], key[1], key[2], key[3])
        print('%-14s %-8s %-4s %4d  %-34s n=%d ok=%d  IAE %s | tr %s | ov %s | s5 %s | rest %s' % (f.replace('.log', ''), MODE_NAME.get(mode, mode), 'pan' if axis == 0 else 'tilt', step, tune_of(ms[0]['run']), len(ms), len(clean), fmt(iae), fmt(tr), fmt(ov), '%.0f ms' % s5['med'] if s5 else 'n/a', '%.1f px' % ss['med'] if ss else 'n/a'))
    print()
    print('=== controller comparison per step and per order ===')
    base = (1, None, None, None, 400, 1600, None, None, None, None, None)
    for f in sorted(allr):
        runs = allr[f]
        by = collections.defaultdict(list)
        for m in runs:
            md = m['run']['mode']
            pi = m['run'].get('pid_i') if md == 5 else None
            ki = m['run']['ki'] if md == 4 else None
            dg = m['run']['dg'] if md == 4 else None
            pp = m['run']['pidp'] if md in (1, 5, 6) else None
            pd = m['run']['pidd'] if md in (1, 5, 6) else None
            by[md, pi, ki, dg, pp, pd, abs(m['run']['bias'])].append(m)
        for step in sorted({k[6] for k in by}):
            pid = [m for m in by.get((1, None, None, None, 300, 1600, step), []) if m['conv'] and m['drop'] == 0]
            if not pid:
                continue
            pidv = [m['iae'] for m in pid]
            for key in sorted(by, key=str):
                mode, pi, ki, dg, pp, pd, st = key
                if st != step or mode == 1:
                    continue
                other = [m for m in by[key] if m['conv'] and m['drop'] == 0]
                if not other:
                    print('  %s step %2d  %-8s no clean run' % (f.replace('.log', ''), step, MODE_NAME.get(mode, mode)))
                    continue
                ov = [m['iae'] for m in other]
                obs, p = mwu_exact(pidv, ov)
                gap = (statistics.median(pidv) - statistics.median(ov)) / statistics.median(pidv) * 100
                pt = [m['trans'] for m in pid]
                ot = [m['trans'] for m in other]
                obs2, p2 = mwu_exact(pt, ot)
                gapt = (statistics.median(pt) - statistics.median(ot)) / statistics.median(pt) * 100
                print('  %-14s step %2d  PID vs %-8s D=%-5s I=%.1f vs %.1f  gap %+6.1f%%  p=%.4f | tr %.2f vs %.2f gap %+6.1f%% p=%.4f' % (f.replace('.log', ''), step, MODE_NAME.get(mode, mode), dg, statistics.median(pidv), statistics.median(ov), gap, p, statistics.median(pt), statistics.median(ot), gapt, p2))
    print()
    print('=== session noise floor: same cell in the two orders ===')
    if len(allr) >= 2:
        fa, fb = (sorted(allr)[0], sorted(allr)[1])
        ca, cb = ({}, {})
        for m in allr[fa]:
            ca.setdefault((m['run']['mode'], m['run'].get('pid_i'), m['run']['ki'], abs(m['run']['bias'])), []).append(m)
        for m in allr[fb]:
            cb.setdefault((m['run']['mode'], m['run'].get('pid_i'), m['run']['ki'], abs(m['run']['bias'])), []).append(m)
        for k in sorted(ca):
            if k not in cb:
                continue
            va = [m['iae'] for m in ca[k] if m['conv'] and m['drop'] == 0]
            vb = [m['iae'] for m in cb[k] if m['conv'] and m['drop'] == 0]
            if not va or not vb:
                continue
            ma, mb = (statistics.median(va), statistics.median(vb))
            print('  %-8s step %2d  order A %.1f  order B %.1f  spread %+.1f%%' % (MODE_NAME.get(k[0], k[0]), k[3], ma, mb, (mb - ma) / ma * 100))
if __name__ == '__main__':
    main()
