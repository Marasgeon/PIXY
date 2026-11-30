import collections
import os
import statistics
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_analyze3 as B
LOGS = os.environ.get('PIXY_LOGS') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs')
OUT = os.path.abspath('figures')
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.size': 9, 'axes.labelsize': 9, 'axes.titlesize': 9, 'legend.fontsize': 7.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8, 'axes.grid': True, 'grid.alpha': 0.3, 'grid.linewidth': 0.5, 'figure.dpi': 150})
ARMS = [(1, 'PID, $P$=300, $D$=1600', 'C0'), (5, 'PID with integral, $I$=64', 'C1'), (6, 'PID with fractional carry', 'C2'), (4, 'FLC v3, $K_i$=0, $D$=1.100', 'C3'), (2, 'FLC v1, shipped', '0.35')]

def runs_of(path):
    rows, ramps, moves = B.read_log(path)
    B.add_e(rows)
    return (B.split_runs(rows), ramps)

def arm_of(run, ki_mode=0.0):
    if run['mode'] == 4:
        if run['ki'] and run['ki'] > 0.0001:
            return 'flc_ki'
        return 'flc'
    if run['mode'] == 5:
        return 'pid_i'
    if run['mode'] == 6:
        return 'pid_frac'
    if run['mode'] == 2:
        return 'flc_v1'
    return 'pid'

def resample(samples, grid):
    t0 = samples[0]['t']
    xs = [s['t'] - t0 for s in samples]
    ys = [s['e'] for s in samples]
    return np.interp(grid, xs, ys)

def fig_step(logname='s8_steps_A.log'):
    runs, _ = runs_of(os.path.join(LOGS, logname))
    grid = np.arange(0, 1201, 10.0)
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8), sharey=True)
    for ax, step in zip(axes, (40, 60)):
        for mode, label, colour in ARMS:
            sel = [r for r in runs if r['mode'] == mode and abs(r['bias']) == step and (r['axis'] == 1) and (arm_of(r) == ('flc' if mode == 4 else 'pid_i' if mode == 5 else 'pid_frac' if mode == 6 else 'flc_v1' if mode == 2 else 'pid')) and (B.metrics(r['samples'], r['bias'], 3000) or {}).get('conv')]
            if len(sel) < 3:
                continue
            traces = np.array([resample(r['samples'], grid) for r in sel])
            med = np.median(traces, axis=0)
            lo = np.percentile(traces, 25, axis=0)
            hi = np.percentile(traces, 75, axis=0)
            ax.plot(grid, med, color=colour, lw=1.4, label=label, ls='--' if mode == 2 else '-')
            ax.fill_between(grid, lo, hi, color=colour, alpha=0.15, lw=0)
        ax.axhline(0, color='0.6', lw=0.7)
        ax.set_title('%d px step, five runs per arm' % step)
        ax.set_xlabel('time after the step (ms)')
    axes[0].set_ylabel('control error $e_{ctrl}$ (px)')
    axes[0].legend(frameon=False, loc='upper right')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'fig_step_v2.pdf'))
    plt.close(fig)
    print('saved fig_step_v2.pdf')

def fig_ramp(logname='s8_ramps.log'):
    path = os.path.join(LOGS, logname)
    if not os.path.exists(path):
        return
    rows, ramps, moves = B.read_log(path)
    B.add_e(rows)
    data = collections.defaultdict(list)
    for seg in ramps:
        rs = seg['rows']
        if len(rs) < 20:
            continue
        t0, t1 = (rs[0]['t'], rs[-1]['t'])
        col = 'pan_ectl' if seg['axis'] == 'pan' else 'tilt_ectl'
        use = [r for r in rs if r['t'] >= t0 + 0.35 * (t1 - t0)]
        if len(use) < 10:
            continue
        rate = (use[-1]['bias'] - use[0]['bias']) / ((use[-1]['t'] - use[0]['t']) / 1000.0)
        if rate <= 1:
            continue
        lags = [r[col] for r in use]
        key = (seg['mode'], round(rate), seg['ki'] if seg['mode'] == 4 else None)
        data[key].append(statistics.median(lags))
    arms = [(1, 'PID, $P$=300, $D$=1600', 'C0', '-'), (5, 'PID with integral', 'C1', '-'), (6, 'PID with fractional carry', 'C2', '-'), (4, 'FLC v3, $D$=1.100', 'C3', '-'), (2, 'FLC v1, shipped', '0.35', '--')]
    fig, (ax_hi, ax_lo) = plt.subplots(2, 1, figsize=(4.8, 3.7), sharex=True, gridspec_kw={'height_ratios': [1.0, 2.2], 'hspace': 0.08})
    fig.subplots_adjust(left=0.11, right=0.88, top=0.96, bottom=0.3, hspace=0.08)
    for mode, label, colour, style in arms:
        xs, ys = ([], [])
        for (m, rate, ki), vals in sorted(data.items()):
            if m != mode:
                continue
            if mode == 4 and ki and (ki > 0.0001):
                continue
            xs.append(rate)
            ys.append(statistics.median(vals))
        if xs:
            for ax in (ax_hi, ax_lo):
                ax.plot(xs, ys, 'o' + style, color=colour, lw=1.3, ms=4, label=label)
    ki_xs = [r for (m, r, k), v in data.items() if m == 4 and k and (k > 0.0001)]
    ki_ys = [statistics.median(v) for (m, r, k), v in data.items() if m == 4 and k and (k > 0.0001)]
    if ki_xs:
        for ax in (ax_hi, ax_lo):
            ax.plot(ki_xs, ki_ys, 's--', color='C3', lw=1.0, ms=4, label='FLC v3, $K_i$=0.004')
    ax_hi.set_ylim(11.0, 21.5)
    ax_lo.set_ylim(-0.5, 8.5)
    ax_hi.spines['bottom'].set_visible(False)
    ax_lo.spines['top'].set_visible(False)
    ax_hi.tick_params(axis='x', which='both', bottom=False, labelbottom=False)
    d = 0.015
    for ax, y in ((ax_hi, 0.0), (ax_lo, 1.0)):
        kwargs = dict(transform=ax.transAxes, color='k', clip_on=False)
        ax.plot((-d, +d), (y - d, y + d), **kwargs)
        ax.plot((1 - d, 1 + d), (y - d, y + d), **kwargs)
    ax_lo.set_xlabel('bias rate (px/s)')
    fig.text(0.015, 0.55, 'steady-state lag (px)', va='center', rotation='vertical', fontsize=9)
    handles, labels = ax_lo.get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', ncol=3, frameon=False, fontsize=6.6, bbox_to_anchor=(0.52, 0.005), columnspacing=1.4, handlelength=1.8, handletextpad=0.5)
    fig.savefig(os.path.join(OUT, 'fig_ramp_v2.pdf'))
    plt.close(fig)
    print('saved fig_ramp_v2.pdf')
if __name__ == '__main__':
    fig_step()
    fig_ramp()
