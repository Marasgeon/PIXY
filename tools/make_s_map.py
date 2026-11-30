import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flc_shape_factor as F
OUT = os.path.abspath('figures')
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.size': 9, 'axes.labelsize': 9, 'axes.titlesize': 9, 'legend.fontsize': 8, 'xtick.labelsize': 8, 'ytick.labelsize': 8, 'figure.dpi': 150})
e = np.linspace(-F.EMAX, F.EMAX, 209)
d = np.linspace(-F.DMAX, F.DMAX, 81)
Z = np.array([[F.S(x, y) for y in d] for x in e])
fig, ax = plt.subplots(figsize=(3.3, 3.1))
im = ax.imshow(Z, origin='lower', aspect='auto', extent=[-F.DMAX, F.DMAX, -F.EMAX, F.EMAX], cmap='viridis', vmin=0.2, vmax=2.5)
pid_d = 1600.0 / 1024.0
pid_match = pid_d / F.D
cs = ax.contour(d, e, Z, levels=[1.0, pid_match], colors=['white', '0.9'], linewidths=[0.7, 1.0], linestyles=['--', '-'])
handles = [plt.Line2D([0], [0], color='white', lw=0.8, ls='--', label='$S$ = 1'), plt.Line2D([0], [0], color='0.9', lw=1.0, ls='-', label='$D\\,S$ = 1.563 (PID)')]
ax.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=2, fontsize=6.5, frameon=False, handlelength=1.6, columnspacing=1.2, handletextpad=0.5)
ax.add_patch(Rectangle((-F.DMAX, -60), 2 * F.DMAX, 120, fill=False, edgecolor='white', linestyle=':', linewidth=1.0))
ax.text(-F.DMAX + 0.6, -51, 'measured step region, $|e|\\leq 60$ px', color='white', fontsize=6.0, va='top', bbox=dict(facecolor='black', alpha=0.55, edgecolor='none', boxstyle='square,pad=0.15'))
ax.set_xlabel('rate of change of error $\\Delta e$ (px/frame)')
ax.set_ylabel('error $e$ (px)')
ax.set_title('$S(e,\\Delta e)$ of the third Sugeno design', fontsize=8.5)
cb = fig.colorbar(im, ax=ax, pad=0.03, fraction=0.046)
cb.set_label('shape factor $S$', fontsize=8)
cb.ax.tick_params(labelsize=7)
fig.tight_layout()
fig.savefig(os.path.join(OUT, 'fig_s_map.pdf'))
fig.savefig(os.path.join(OUT, 'fig_s_map.png'), dpi=200)
print('saved', os.path.join(OUT, 'fig_s_map.pdf'))
