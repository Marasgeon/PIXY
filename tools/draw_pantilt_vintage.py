import math
import os
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vintage import INK, INK_FAINT, INK_SOFT, PAPER, Plate, paper_background
L_F = 2.85
B = 2.25
H = 0.3
R = 0.42
COL_X = 0.3
COL_R = 0.26
COL_TOP = 3.35
CAM_W, CAM_D, CAM_H = (1.14, 0.86, 0.84)
PAN = math.radians(-28.0)
TILT = math.radians(16.0)

def rot_z(a):
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]], float)

def rot_x(a):
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]], float)

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'figures'
    fig, ax = plt.subplots(figsize=(7.4, 5.8))
    p = Plate(ax, lw=1.0)
    x0, x1 = (-L_F / 2, L_F / 2)
    y0, y1 = (-B / 2, B / 2)
    p.poly([(x0, y0, 0), (x1, y0, 0), (x1, y0, H), (x0, y0, H)], fc=PAPER, ec=INK, lw=1.0, hatch='///', z=3)
    p.poly([(x0, y1, 0), (x1, y1, 0), (x1, y1, H), (x0, y1, H)], fc=PAPER, ec=INK, lw=1.0, z=2)
    p.poly([(x0, y0, H), (x1, y0, H), (x1, y1, H), (x0, y1, H)], fc=PAPER, ec=INK, lw=1.0, z=4)

    def wheel(cy, z):
        cx = L_F / 2 - 0.48
        th = np.linspace(0, 2 * math.pi, 72)
        rim = [(cx + R * math.cos(a), cy, R + R * math.sin(a)) for a in th]
        p.poly(rim, fc=PAPER, ec=INK, lw=1.0, z=z)
        for a in np.linspace(0, 2 * math.pi, 20):
            p.line([(cx, cy, R), (cx + R * math.cos(a), cy, R + R * math.sin(a))], INK_FAINT, 0.42, z=z + 1)
        p.line([(cx, cy - 0.12, R), (cx, cy + 0.12, R)], INK, 0.8, z=z + 2)
    wheel(B / 2 + 0.03, 1)
    wheel(-B / 2 - 0.03, 5)
    p.cylinder(COL_X, 0.0, H, COL_TOP, COL_R, ec=INK, lw=1.0)
    Rz = rot_z(PAN)
    Rx = rot_x(TILT)
    o2 = np.array([COL_X, 0.0, COL_TOP])
    o3 = o2 + Rz @ np.array([0.0, 0.0, 0.34])
    yoke = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            yoke.append(o2 + Rz @ np.array([sx * 0.26, 0.0, sz * 0.1]))
    for i, j in ((0, 1), (2, 3), (0, 2), (1, 3)):
        p.line([yoke[i], yoke[j]], INK, 0.9, z=5)
    corners = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                corners.append(o3 + Rx @ np.array([sx * CAM_W / 2, sy * CAM_D / 2, sz * CAM_H / 2]))
    for i in range(8):
        for j in range(i + 1, 8):
            d = sum((abs(a - b) for a, b in zip(np.unravel_index(i, (2, 2, 2)), np.unravel_index(j, (2, 2, 2)))))
            if d == 1:
                p.line([corners[i], corners[j]], INK, 0.9, z=6)
    lens_a = o3 + Rx @ np.array([0.0, -CAM_D / 2 - 0.1, 0.0])
    lens_b = o3 + Rx @ np.array([0.0, -CAM_D / 2 - 0.26, 0.0])
    p.line([lens_a, lens_b], INK, 1.0, z=7)
    oc = lens_b
    p.axis3((-3.95, 1.05, 0.0), (1, 0, 0), (0, 1, 0), (0, 0, 1), scale=0.8, labels=('$X_0$', '$Y_0$', '$Z_0$'), fs=9.5, bold=True)
    p.label((-3.95, 1.05, -0.2), '$O_0$', fs=9.5, bold=True)
    p.axis3((0.3, -0.7, H), (1, 0, 0), (0, 1, 0), (0, 0, 1), scale=0.55, labels=('$X_P$', '$Y_P$', '$Z_P$'), fs=8.5)
    e1 = Rz @ np.array([1.0, 0.0, 0.0])
    e2 = Rz @ np.array([0.0, 1.0, 0.0])
    e3 = Rz @ np.array([0.0, 0.0, 1.0])
    p.arrow(tuple(o2 + Rz @ np.array([0.0, 0.0, -0.62])), tuple(o2 + Rz @ np.array([0.0, 0.0, -0.62]) + e2 * 0.62), color=INK, lw=0.9)
    p.label(tuple(o2 + Rz @ np.array([0.0, 0.0, -0.62]) + e2 * 0.8), '$Z_{1,2}$', fs=8.0)
    f1 = Rx @ np.array([1.0, 0.0, 0.0])
    f2 = Rx @ np.array([0.0, 1.0, 0.0])
    f3 = Rx @ np.array([0.0, 0.0, 1.0])
    p.arrow(tuple(o3 + Rx @ np.array([0.5, 0.0, -0.34])), tuple(o3 + Rx @ np.array([0.5, 0.0, -0.34]) + f1 * 0.5), color=INK, lw=0.9)
    p.label(tuple(o3 + Rx @ np.array([0.5, 0.0, -0.34]) + f1 * 0.66), '$X_3$', fs=8.0)
    g1 = Rx @ np.array([1.0, 0.0, 0.0])
    g2 = Rx @ np.array([0.0, 1.0, 0.0])
    g3 = Rx @ np.array([0.0, 0.0, 1.0])
    p.axis3(oc + Rx @ np.array([0.0, 0.0, 0.3]), g1, g2, g3, scale=0.55, labels=('$X_c$', '$Y_c$', '$Z_c$'), fs=8.5, bold=True)
    p.arc((COL_X, 0.0, COL_TOP * 0.62), (0.0, 0.0, 1.0), COL_R * 2.0, math.radians(215), math.radians(335), color=INK, lw=0.85)
    p.label((COL_X - 1.0, -0.45, COL_TOP * 0.72), '$\\theta_1$', fs=10.5)
    tilt_centre = o2 + Rz @ np.array([0.0, 0.0, 0.3])
    tilt_axis = Rz @ np.array([1.0, 0.0, 0.0])
    p.arc(tuple(tilt_centre), tuple(tilt_axis), 0.78, math.radians(135), math.radians(250), color=INK, lw=0.85)
    p.label(tuple(tilt_centre + Rz @ np.array([0.62, 0.1, 0.5])), '$\\tau_3,\\ \\theta_3$', fs=9.5)
    for sy in (-1, 1):
        cy = sy * (B / 2 + 0.03)
        cx = L_F / 2 - 0.48
        p.arc((cx, cy, R), (0.0, 1.0, 0.0), R * 1.3, math.radians(120), math.radians(300), color=INK, lw=0.75)
    p.label((L_F / 2 + 0.02, -B / 2 - 0.5, 0.2), '$\\tau_R$', fs=9.5)
    p.label((L_F / 2 - 0.3, B / 2 + 0.52, 0.2), '$\\tau_L$', fs=9.5)
    p.dim((x0, y0, 0.0), (x0, y1, 0.0), '$b$', offset=0.48, fs=9.5)
    p.dim((x0, y0, -0.03), (x1, y0, -0.03), '$l_F$', offset=0.5, fs=9.5)
    p.dim((x1 - 0.3, y1 + 0.1, 0.0), (x1 - 0.3, y1 + 0.1, 2 * R), '$2r$', offset=0.4, fs=9.5)
    p.dim((COL_X + 0.7, -0.55, H), (COL_X + 0.7, -0.55, COL_TOP), '$l_Z$', offset=0.38, fs=9.5)
    p.leader(tuple(o3 + Rx @ np.array([0.0, 0.0, CAM_H / 2 + 0.06])), (2.55, 1.15, COL_TOP + 1.05), 'Camera', fs=10)
    p.leader(tuple(o3 + Rx @ np.array([0.6, 0.0, 0.0])), (3.35, 1.35, COL_TOP + 0.35), 'Tilt', fs=10)
    p.leader(tuple(np.array([COL_X, -COL_R, H + 0.45])), (-1.05, -1.95, H + 1.05), 'Pan', fs=10)
    lim = ax.dataLim
    x0p, x1p = lim.intervalx
    y0p, y1p = lim.intervaly
    mx, my = (0.42, 0.42)
    x0p, x1p = (x0p - mx, x1p + mx)
    y0p, y1p = (y0p - my, y1p + my)
    ratio = (x1p - x0p) / (y1p - y0p)
    want = 1.42
    if ratio < want:
        d = (y1p - y0p) * (want / ratio - 1) / 2
        y0p, y1p = (y0p - d, y1p + d)
    else:
        d = (x1p - x0p) * (1 - want / ratio) / 2
        x0p, x1p = (x0p - d, x1p + d)
    ax.set_xlim(x0p, x1p)
    ax.set_ylim(y0p, y1p)
    paper_background(ax, seed=11, grain=0.012)
    for inset, lw in ((0.0, 1.2), (0.011, 0.5)):
        ax.add_patch(plt.Rectangle((inset, inset), 1 - 2 * inset, 1 - 2 * inset, transform=ax.transAxes, fill=False, ec=INK, lw=lw, zorder=20, alpha=0.75))
    fig.patch.set_facecolor(PAPER)
    fig.subplots_adjust(left=0.015, right=0.985, top=0.985, bottom=0.015)
    os.makedirs(out, exist_ok=True)
    fig.savefig(os.path.join(out, 'fig_pantilt_vintage.pdf'), facecolor=PAPER)
    fig.savefig(os.path.join(out, 'fig_pantilt_vintage.png'), dpi=240, facecolor=PAPER)
    print('saved fig_pantilt_vintage.pdf')
if __name__ == '__main__':
    main()
