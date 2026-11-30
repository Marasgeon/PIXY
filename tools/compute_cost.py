import collections
import os
import statistics
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_analyze3 as B
LOGS = os.environ.get('PIXY_LOGS') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs')
FRAME_US = 16200.0
NAMES = {1: 'PID', 2: 'Sugeno v1, shipped', 3: 'Sugeno v2', 4: 'Sugeno v3', 5: 'PID with integral', 6: 'PID with fractional carry'}

def main(files):
    per = collections.defaultdict(list)
    for f in files:
        path = os.path.join(LOGS, f)
        if not os.path.exists(path):
            print('missing', path)
            continue
        rows, ramps, moves = B.read_log(path)
        B.add_e(rows)
        for r in B.split_runs(rows):
            if r['axis'] != 1:
                continue
            for s in r['samples']:
                if s.get('du'):
                    per[r['mode']].append(s['du'])
    print('%-28s %8s %6s %6s %8s' % ('controller', 'median', 'min', 'max', 'share'))
    for m in sorted(per):
        v = per[m]
        print('%-28s %8.1f %6d %6d %7.2f%%' % (NAMES.get(m, str(m)), statistics.median(v), min(v), max(v), 100.0 * statistics.median(v) / FRAME_US))
if __name__ == '__main__':
    main(sys.argv[1:] or ['s8_steps_A.log', 's8_steps_B.log'])
