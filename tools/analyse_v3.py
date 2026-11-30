import collections
import math
import os
import random
import statistics
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse_step_matrix import load, mwu_exact
LOGS = os.environ.get('PIXY_LOGS') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs')
TAIL_S = 2.7

def arm_name(m):
    r = m['run']
    if r['mode'] == 1:
        return 'PID'
    if r['mode'] == 2:
        return 'shipped'
    if r['mode'] == 4:
        return 'Sugeno Ki=%.3f' % r['ki']
    if r['mode'] == 5:
        return 'PID+I'
    if r['mode'] == 6:
        return 'PID+carry'
    return 'mode%d' % r['mode']

def cells(path):
    runs, _ = load(path)
    out = collections.defaultdict(list)
    for m in runs:
        if not (m['conv'] and m['drop'] == 0):
            continue
        out[arm_name(m), abs(m['run']['bias'])].append(m)
    return out

def med(ms, key):
    return statistics.median([m[key] for m in ms])

def offset_corrected(ms):
    return med(ms, 'iae') - med(ms, 'ss') * TAIL_S

def corrected_gap(pid_ms, other_ms):
    p = offset_corrected(pid_ms)
    o = offset_corrected(other_ms)
    return (p - o) / p * 100.0

def table_step_offsets():
    print('=== offset-corrected step IAE, cell level ===')
    print('corrected = median IAE - median resting error * %.1f s' % TAIL_S)
    for f in ('s8_steps_A.log', 's8_steps_B.log'):
        c = cells(os.path.join(LOGS, f))
        print('--', f)
        for step in (20, 40, 60):
            pid = c.get(('PID', step), [])
            if not pid:
                continue
            print('  step %2d  PID %.1f -> %.2f' % (step, med(pid, 'iae'), offset_corrected(pid)))
            for arm in ('Sugeno Ki=0.000', 'Sugeno Ki=0.004', 'PID+I', 'PID+carry', 'shipped'):
                ms = c.get((arm, step), [])
                if not ms:
                    continue
                print('      %-16s %5.1f -> %6.2f   gap %+6.1f%%  n=%d' % (arm, med(ms, 'iae'), offset_corrected(ms), corrected_gap(pid, ms), len(ms)))

def table_secondary():
    print()
    print('=== secondary metrics, step matrix ===')
    for f in ('s8_steps_A.log', 's8_steps_B.log'):
        c = cells(os.path.join(LOGS, f))
        print('--', f)
        for arm in ('PID', 'PID+I', 'PID+carry', 'Sugeno Ki=0.000', 'Sugeno Ki=0.004', 'shipped'):
            for step in (20, 40, 60):
                ms = c.get((arm, step), [])
                if not ms:
                    continue
                s5 = [m['settle5'] for m in ms if m['settle5'] >= 0]
                print('  %-16s %2d  n=%d  ov %4.1f  s5 %6s  rest %4.2f  IAE %5.1f' % (arm, step, len(ms), med(ms, 'overshoot'), '%.0f' % statistics.median(s5) if s5 else 'n/a', med(ms, 'ss'), med(ms, 'iae')))

def cv_values():
    print()
    print('=== within-cell coefficient of variation, PID baseline ===')
    vals = []
    for f in ('s8_steps_A.log', 's8_steps_B.log'):
        c = cells(os.path.join(LOGS, f))
        for step in (20, 40, 60):
            ms = c.get(('PID', step), [])
            if len(ms) < 2:
                continue
            v = [m['iae'] for m in ms]
            cv = statistics.pstdev(v) / statistics.mean(v) * 100.0
            vals.append(cv)
            print('  %s step %2d  %.1f%%' % (f, step, cv))
    print('  median %.1f%%  maximum %.1f%%' % (statistics.median(vals), max(vals)))

def lognormal(n, cv, rng):
    sigma = (1.0 + cv * cv) ** 0.5
    sigma = math.log(sigma) ** 0.5 if sigma > 1.0 else 0.0
    mu = -0.5 * sigma * sigma
    return [rng.lognormvariate(mu, sigma) for _ in range(n)]

def one_order(cv, factor, rng):
    a = lognormal(5, cv, rng)
    b = [x * factor for x in lognormal(5, cv, rng)]
    _, p = mwu_exact(a, b)
    gap = (statistics.median(a) - statistics.median(b)) / statistics.median(a) * 100.0
    return (gap, p)

def rule_power(cv, difference, trials=6000, seed=7):
    rng = random.Random(seed)
    factor = 1.0 - difference
    hits = 0
    for _ in range(trials):
        g1, p1 = one_order(cv, factor, rng)
        g2, p2 = one_order(cv, factor, rng)
        if g1 > 30 and g2 > 30 and (p1 < 0.05) and (p2 < 0.05):
            hits += 1
    return hits / trials

def table_power():
    print()
    print('=== power of the rule as applied ===')
    print('gap > 30 percent and exact p < 0.05 in both orders, 5 vs 5 per order')
    for label, cv in (('median cell', 0.161), ('worst cell', 0.211), ('worst arm', 0.3)):
        print('  %s, CV %.1f%%' % (label, cv * 100))
        for d in (0.3, 0.35, 0.4, 0.45, 0.5):
            print('    difference %2.0f%%  power %.3f' % (d * 100, rule_power(cv, d)))

def table_artefact():
    print()
    print('=== artefact session: five repetitions per cell ===')
    for f in ('s9_tuning_ab_A.log', 's9_tuning_ab_B.log'):
        runs, _ = load(os.path.join(LOGS, f))
        print('--', f)
        c = collections.defaultdict(list)
        for m in runs:
            r = m['run']
            if not (m['conv'] and m['drop'] == 0):
                continue
            if r['mode'] == 1:
                key = 'PID P=%d D=%d' % (r['pidp'], r['pidd'])
            elif r['mode'] == 4:
                key = 'Sugeno K1=%.3f D=%.3f' % (r['k1'], r['dg'])
            else:
                continue
            c[key, abs(r['bias'])].append(m)
        for key in sorted(c, key=lambda k: (k[1], k[0])):
            ms = c[key]
            s5 = [m['settle5'] for m in ms if m['settle5'] >= 0]
            print('  %-24s step %2d n=%d IAE %5.1f ov %4.1f s5 %6s rest %4.2f' % (key[0], key[1], len(ms), med(ms, 'iae'), med(ms, 'overshoot'), '%.0f' % statistics.median(s5) if s5 else 'n/a', med(ms, 'ss')))

def table_ladder_sensitivity():
    print()
    print('=== ladder sensitivity, selected Sugeno cell against each compliant PID cell ===')
    files = ['s7_tilt_pid_ladder.log', 's7_tilt_pid_ladder2.log', 's7_tilt_flc_ladder.log', 's7_tilt_flc_ladder2.log']
    c = collections.defaultdict(list)
    for f in files:
        runs, _ = load(os.path.join(LOGS, f))
        for m in runs:
            r = m['run']
            if not (m['conv'] and m['drop'] == 0):
                continue
            if r['mode'] == 1:
                key = ('PID', float(r['pidp']), float(r['pidd']))
            elif r['mode'] == 4:
                key = ('Sugeno', float(r['k1']), float(r['dg']))
            else:
                continue
            c[key, abs(r['bias'])].append(m)
    pid_cells = sorted({k[0] for k in c if k[0][0] == 'PID' and med(c[k[0], 40], 'overshoot') <= 8.0 and (med(c[k[0], 60], 'overshoot') <= 12.0)})
    flc_cells = sorted({k[0] for k in c if k[0][0] == 'Sugeno' and med(c[k[0], 40], 'overshoot') <= 8.0 and (med(c[k[0], 60], 'overshoot') <= 12.0)})
    selected_flc = ('Sugeno', 0.391, 1.1)
    print('  compliant PID cells:', pid_cells)
    print('  compliant Sugeno cells:', flc_cells)
    print('  selected Sugeno cell:', selected_flc)
    for pc in pid_cells:
        p40 = med(c[pc, 40], 'iae')
        p60 = med(c[pc, 60], 'iae')
        f40 = med(c[selected_flc, 40], 'iae')
        f60 = med(c[selected_flc, 60], 'iae')
        g40 = (p40 - f40) / p40 * 100.0
        g60 = (p60 - f60) / p60 * 100.0
        print('  PID P=%.0f D=%.0f  sum %.1f  gap 40 %+5.1f%%  60 %+5.1f%%' % (pc[1], pc[2], p40 + p60, g40, g60))
    print('  selected Sugeno sum %.1f' % (med(c[selected_flc, 40], 'iae') + med(c[selected_flc, 60], 'iae')))

def main():
    table_step_offsets()
    table_secondary()
    cv_values()
    table_power()
    table_artefact()
    table_ladder_sensitivity()
if __name__ == '__main__':
    main()
