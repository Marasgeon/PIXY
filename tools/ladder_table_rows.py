import os
import statistics
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse_step_matrix import load
LOGS = os.environ.get('PIXY_LOGS') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs')

def collect(files, flc):
    out = {}
    for f in files:
        path = os.path.join(LOGS, f)
        if not os.path.exists(path):
            continue
        runs, _ = load(path)
        for m in runs:
            r = m['run']
            if flc:
                key = (r['k1'], r['dg'])
            else:
                key = (float(r['pidp']), float(r['pidd']))
            out.setdefault((key, abs(r['bias'])), []).append(m)
    return out

def cell(c, step):
    ms = [m for m in c.get(step, []) if m['conv'] and m['drop'] == 0]
    if not ms:
        return None
    iae = sorted((m['iae'] for m in ms))
    ov = statistics.median([m['overshoot'] for m in ms])
    if len(iae) > 1:
        q = statistics.quantiles(iae, n=4, method='inclusive')
        iqr = '%s to %s' % ('%.1f' % q[0], '%.1f' % q[2])
    else:
        iqr = 'n/a'
    return (statistics.median(iae), iqr, ov, len(ms))

def rows(files, flc, labels):
    c = collect(files, flc)
    by = {}
    for (key, step), ms in c.items():
        by.setdefault(key, {})[step] = ms
    for key in sorted(by):
        a = cell(by[key], 40)
        b = cell(by[key], 60)
        if not a or not b:
            continue
        total = a[0] + b[0]
        ok = a[2] <= 8.0 and b[2] <= 12.0
        print('  %s & %.1f [%s] & %.1f [%.1f] & %4.1f & %4.1f & %5.1f & %s \\\\' % (labels(key), a[0], a[1], b[0], b[2], a[2], b[2], total, 'yes' if ok else 'no'))
if __name__ == '__main__':
    print('PID rows')
    rows(['s7_tilt_pid_ladder.log', 's7_tilt_pid_ladder2.log'], False, lambda k: '$P=%d$, $D=%d$' % (k[0], k[1]))
    print()
    print('FLC rows')
    rows(['s7_tilt_flc_ladder.log', 's7_tilt_flc_ladder2.log'], True, lambda k: '$K_1=%.3f$, $D=%.3f$' % (k[0], k[1]))
