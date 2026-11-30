import os
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath('figures')
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.size': 9, 'axes.labelsize': 9, 'axes.titlesize': 9, 'legend.fontsize': 7.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8, 'axes.grid': True, 'grid.alpha': 0.3, 'grid.linewidth': 0.5, 'figure.dpi': 150})

def mf_tri(x, a, b, c):
    if x <= a or x >= c:
        return 0.0
    if x == b:
        return 1.0
    if x < b:
        return (x - a) / (b - a)
    return (c - x) / (c - b)

def flc_v1(e):
    e = int(e)
    eNeg = mf_tri(e, -320, -160, 0)
    eZero = mf_tri(e, -160, 0, 160)
    ePos = mf_tri(e, 0, 160, 320)
    deZero = mf_tri(0, -100, 0, 100)
    w2, z2 = (eNeg * deZero, -0.9 * e)
    w5, z5 = (eZero * deZero, 0.0)
    w8, z8 = (ePos * deZero, -0.9 * e)
    w = w2 + w5 + w8
    if w < 1e-06:
        return 0
    out = (w2 * z2 + w5 * z5 + w8 * z8) / w
    return -int(out)

def main():
    err = [x / 4.0 for x in range(-416, 417)]
    pid_tuned = [300.0 * e / 1024.0 for e in err]
    pid_stock = [500.0 * e / 1024.0 for e in err]
    v1 = [flc_v1(round(e)) if abs(round(e)) <= 104 else 0 for e in err]
    v3 = [0.391 * e for e in err]
    fig, ax = plt.subplots(figsize=(6.5, 2.9))
    ax.plot(err, pid_stock, color='0.55', lw=1.0, ls=':', label='PID, stock $P$ = 500')
    ax.plot(err, pid_tuned, color='C0', lw=1.6, label='PID, tuned $P$ = 300')
    ax.plot(err, v1, color='C3', lw=1.6, label='FLC v1 (shipped Sugeno)')
    ax.plot(err, v3, color='C2', lw=1.6, label='FLC v3, $K_1$ = 0.391')
    ax.axhline(0, color='0.7', lw=0.6)
    ax.axvline(0, color='0.7', lw=0.6)
    ax.axhspan(-1, 1, color='C3', alpha=0.15, lw=0)
    for xx in (-13.3, 13.3):
        ax.plot([xx, xx], [-1, 1], color='C3', lw=1.2)
    ax.annotate('FLC v1 cannot move at all\ninside $\\pm 13$ px', xy=(12.5, 0), xytext=(30, -26), fontsize=7.5, color='C3', arrowprops=dict(arrowstyle='->', color='C3', lw=0.8))
    ax.set_xlabel('steady-state error $e$ (px)')
    ax.set_ylabel('servo increment per frame (units)')
    ax.set_xlim(-104, 104)
    ax.set_ylim(-30, 62)
    ax.legend(loc='upper left', frameon=False, ncol=2)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'fig_control_surface.pdf'))
    plt.close(fig)
    print('saved', os.path.join(OUT, 'fig_control_surface.pdf'))
if __name__ == '__main__':
    main()
