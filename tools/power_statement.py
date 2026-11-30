import math
import os
import random
import statistics
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse_step_matrix import mwu_exact, load
LOGS = os.environ.get('PIXY_LOGS') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs')

def lognormal(n, cv, rng):
    sigma = (1.0 + cv * cv) ** 0.5
    sigma = math.log(sigma) ** 0.5 if sigma > 1.0 else 0.0
    mu = -0.5 * sigma * sigma
    return [rng.lognormvariate(mu, sigma) for _ in range(n)]

def power(cv, factor, trials=4000, seed=7):
    rng = random.Random(seed)
    hits = 0
    for _ in range(trials):
        a = lognormal(5, cv, rng)
        b = [x * factor for x in lognormal(5, cv, rng)]
        _, p = mwu_exact(a, b)
        if p is not None and p < 0.05:
            hits += 1
    return hits / trials

def boot_ci(a, b, trials=4000, seed=11):
    rng = random.Random(seed)
    diffs = []
    for _ in range(trials):
        sa = [rng.choice(a) for _ in a]
        sb = [rng.choice(b) for _ in b]
        diffs.append(statistics.median(sa) - statistics.median(sb))
    diffs.sort()
    lo = diffs[int(0.025 * trials)]
    hi = diffs[int(0.975 * trials) - 1]
    return (lo, hi)

def main():
    files = ['s8_steps_A.log', 's8_steps_B.log']
    allr = {}
    for f in files:
        path = os.path.join(LOGS, f)
        if not os.path.exists(path):
            continue
        runs, _ = load(path)
        allr[f] = runs
    cvs = []
    for f, runs in allr.items():
        cells = {}
        for m in runs:
            if m['run']['mode'] != 1 or not m['conv'] or m['drop'] != 0:
                continue
            cells.setdefault(abs(m['run']['bias']), []).append(m['iae'])
        for step, vals in cells.items():
            if len(vals) > 1:
                cvs.append(statistics.pstdev(vals) / statistics.mean(vals))
    if cvs:
        print('baseline within-cell coefficient of variation: %s' % ', '.join(('%.1f%%' % (c * 100) for c in cvs)))
        cv = statistics.median(cvs)
    else:
        cv = 0.15
    print('median baseline within-cell coefficient of variation: %.1f%%' % (cv * 100))
    print()
    print('power of the exact Mann-Whitney test, five runs against five runs,')
    print('alpha = 0.05, simulated at the measured dispersion')
    cv_max = max(cvs) if cvs else cv
    for label, c in (('median cell', cv), ('worst cell', cv_max)):
        print('  %s, coefficient of variation %.1f percent' % (label, c * 100))
        print('    difference   power')
        for d in (0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5):
            print('    %5.0f%%      %.2f' % (d * 100, power(c, 1.0 + d)))
    print()
    print('bootstrap intervals for the median difference, PID minus other')
    for f, runs in sorted(allr.items()):
        cells = {}
        for m in runs:
            md = m['run']['mode']
            pi = m['run'].get('pid_i') if md == 5 else None
            ki = m['run']['ki'] if md == 4 else None
            if not m['conv'] or m['drop'] != 0:
                continue
            cells.setdefault((md, pi, ki, abs(m['run']['bias'])), []).append(m['iae'])
        for key in sorted(cells, key=str):
            md, pi, ki, step = key
            if md == 1 or (1, None, None, step) not in cells:
                continue
            a = cells[1, None, None, step]
            b = cells[key]
            if len(a) < 3 or len(b) < 3:
                continue
            lo, hi = boot_ci(a, b)
            print('  %-14s step %2d  PID %5.1f  other %5.1f  difference %+5.1f  95%% CI %+5.1f to %+5.1f' % (f.replace('.log', ''), step, statistics.median(a), statistics.median(b), statistics.median(a) - statistics.median(b), lo, hi))
if __name__ == '__main__':
    main()
