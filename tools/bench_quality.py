_USAGE_TEXT_ = 'Classify a bench log by the quality of its own idle (free-tracking) rows.\n\nWhy this exists\n---------------\nThe pre-flight gate reports ONE number at the start of a run, from a mean.\nThat is not enough to decide whether a log is usable, because:\n\n  * the Pixy occasionally reports a one-frame centroid jump of up to ~48 px,\n    which a mean turns into a false alarm;\n  * the bench changed during the session (see BENCH2_REPORT.md), so a log can\n    start clean and end degraded, or the other way round.\n\nThis script measures every log on its own data.  Two numbers are reported:\n\n  jitter   the 90th percentile of the frame-to-frame change of the measured\n           error |de| over the idle rows.  This is the detection noise: in a\n           clean scene the blob centroid is stable to 0-1 px per frame, in a dim\n           scene it wanders by several px per frame.  It is the quantity that\n           decides whether a 20 px step is measurable at all.\n  offset   the median measured error over the same rows.  This is where the\n           rig is parked (the servo has no integral term, so it rests a few px\n           off the target).  It is reported for information only: it is the\n           same for every controller in a session, so it does not bias a\n           same-session A/B, and the step metrics are dominated by the 20-60 px\n           excursion.\n\n"I idle row" means: no bias injected, not inside a ramp, and the error does\nnot move by more than SETTLE_DPX between the neighbouring frames.  The last\ntest removes the return transient: when the driver clears the bias the\ncontroller drives the camera back from the 20-60 px offset it was holding, and\nthose frames are the tail of a step, not bench noise.\n\n    python3 ino/tools/bench_quality.py ino/logs/*.log ab9.log\n'
import os
import statistics
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_analyze2 as ba
SETTLE_DPX = 2
JITTER_OK = 1.5
JITTER_BAD = 3.0

def idle_rows(rows):
    n = len(rows)
    out = []
    for i in range(1, n - 1):
        r = rows[i]
        if r['ramp'] or abs(r['bias']) != 0:
            continue
        if abs(r['tilt_e'] - rows[i - 1]['tilt_e']) > SETTLE_DPX:
            continue
        if abs(rows[i + 1]['tilt_e'] - r['tilt_e']) > SETTLE_DPX:
            continue
        out.append(i)
    return out

def axis_measure(rows, idx, col):
    de = []
    vals = []
    for k, i in enumerate(idx):
        vals.append(rows[i][col])
        if k:
            de.append(abs(rows[i][col] - rows[idx[k - 1]][col]))
    if len(vals) < 50:
        return (None, None, len(vals))
    de.sort()
    jit = de[int(0.9 * (len(de) - 1))]
    return (jit, statistics.median(vals), len(vals))

def main(argv):
    if not argv:
        print(_USAGE_TEXT_)
        return 1
    print('%-22s %8s %8s %8s %7s %7s %s' % ('log', 'tilt jit', 'pan jit', 'offset', 'frames', 'lost', 'verdict'))
    print('-' * 86)
    for path in argv:
        try:
            rows, _, _ = ba.read_log(path)
        except Exception as exc:
            print('%-22s  unreadable: %s' % (os.path.basename(path), exc))
            continue
        if not rows:
            print('%-22s  no rows' % os.path.basename(path))
            continue
        ba.add_e(rows)
        idx = idle_rows(rows)
        tjit, toff, n = axis_measure(rows, idx, 'tilt_e')
        pjit, poff, _ = axis_measure(rows, idx, 'pan_e')
        lost = max([r['lost'] for r in rows if r['lost'] is not None] or [0])
        if tjit is None:
            verdict = 'no idle samples'
        elif tjit <= JITTER_OK:
            verdict = 'CLEAN'
        elif tjit <= JITTER_BAD:
            verdict = 'marginal (20 px step still measurable)'
        else:
            verdict = 'SUSPECT (noise floor too high for 20 px steps)'
        if lost:
            verdict += ' + %d dropped frames' % lost
        print('%-22s %8s %8s %8s %7d %7d %s' % (os.path.basename(path), '%.1f' % tjit if tjit is not None else '-', '%.1f' % pjit if pjit is not None else '-', '%+.1f' % toff if toff is not None else '-', n, lost, verdict))
    return 0
if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
