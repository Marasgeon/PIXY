import os
import statistics
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse_step_matrix import load, mwu_exact
LOGS = os.environ.get('PIXY_LOGS') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs')

def cells(files):
    out = {}
    for f in files:
        path = os.path.join(LOGS, f)
        if not os.path.exists(path):
            continue
        runs, _ = load(path)
        for m in runs:
            r = m['run']
            if r['mode'] == 4:
                key = ('FLC v3', 'K1=%.3f' % r['k1'], 'D=%.3f' % r['dg'])
            else:
                key = ('PID', 'P=%d' % r['pidp'], 'D=%d' % r['pidd'])
            k = (key, abs(r['bias']))
            out.setdefault(k, []).append(m)
    return out

def rule(c):
    rows = {}
    for (key, step), ms in c.items():
        rows[step] = ms
    if 40 not in rows or 60 not in rows:
        return None
    vals = {}
    for step in (40, 60):
        ms = [m for m in rows[step] if m['conv'] and m['drop'] == 0]
        vals[step] = (statistics.median([m['iae'] for m in ms]), statistics.median([m['overshoot'] for m in ms]), len(ms))
    total = vals[40][0] + vals[60][0]
    ok = vals[40][1] <= 0.2 * 40 and vals[60][1] <= 0.2 * 60
    return (ok, total, vals)

def main():
    pid_files = ['s7_tilt_pid_ladder.log', 's7_tilt_pid_ladder2.log']
    flc_files = ['s7_tilt_flc_ladder.log', 's7_tilt_flc_ladder2.log']
    for label, files in (('PID', pid_files), ('FLC v3', flc_files)):
        print('=== %s ladder ===' % label)
        c = cells(files)
        by = {}
        for (key, step), ms in c.items():
            by.setdefault(key, {})[step] = ms
        rows = []
        for key, d in by.items():
            r = rule({k: v for k, v in c.items() if k[0] == key})
            if r is None:
                continue
            ok, total, vals = r
            rows.append((total, ok, key, vals))
        rows.sort()
        for total, ok, key, vals in rows:
            print('  %-8s %-12s %-12s  40 px %5.1f (ov %4.1f px)  60 px %5.1f (ov %4.1f px)  sum %5.1f  %s' % (key[0], key[1], key[2], vals[40][0], vals[40][1], vals[60][0], vals[60][1], total, 'compliant' if ok else 'rejected on overshoot'))
        comp = [r for r in rows if r[1]]
        if comp:
            print('  selected by the rule: %s %s %s (sum %.1f)' % (comp[0][2][0], comp[0][2][1], comp[0][2][2], comp[0][0]))
        print()
if __name__ == '__main__':
    main()
