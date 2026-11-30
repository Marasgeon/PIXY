import math
import numpy as np
PAPER = '#F3E8D2'
PAPER_EDGE = '#E7D8BA'
INK = '#33261A'
INK_SOFT = '#6B543A'
INK_FAINT = '#9A8468'
RUST = '#7A4526'
C30 = math.cos(math.radians(30.0))
S30 = math.sin(math.radians(30.0))

def P(x, y, z):
    return ((x - y) * C30, z - (x + y) * S30)

def Pdir(dx, dy, dz):
    return ((dx - dy) * C30, dz - (dx + dy) * S30)

def pts3(seq):
    return [P(*p) for p in seq]

class Plate:

    def __init__(self, ax, lw=1.0):
        self.ax = ax
        self.lw = lw
        self.ax.set_aspect('equal', adjustable='datalim')
        self.ax.axis('off')

    def line(self, seq, color=INK, lw=None, ls='-', z=3, alpha=1.0):
        xs, ys = zip(*pts3(seq))
        self.ax.plot(xs, ys, color=color, lw=self.lw if lw is None else lw, ls=ls, solid_capstyle='round', zorder=z, alpha=alpha)

    def poly(self, seq, fc='none', ec=INK, lw=None, ls='-', hatch=None, z=2, alpha=1.0):
        xs, ys = zip(*pts3(seq))
        self.ax.fill(xs, ys, fc=fc, ec=ec, lw=self.lw if lw is None else lw, ls=ls, hatch=hatch, zorder=z, alpha=alpha, joinstyle='round')

    def box(self, x0, x1, y0, y1, z0, z1, ec=INK, lw=None, hatch=None, hidden=True, z=2):
        b = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        near = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
        self.poly(near, fc=PAPER, ec=ec, lw=lw, hatch=hatch, z=z)
        top = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        self.poly(top, fc=PAPER, ec=ec, lw=lw, z=z + 1)
        self.line([b[4], b[5], b[6], b[7], b[4]], ec, lw, z=z + 2)
        self.line([b[0], b[1], b[2], b[3], b[0]], ec, lw, z=z + 2)
        if hidden:
            w = self.lw if lw is None else lw
            self.line([b[0], b[4]], INK_FAINT, w * 0.7, ls=(0, (3, 3)), z=z - 1)
            self.line([b[3], b[7]], INK_FAINT, w * 0.7, ls=(0, (3, 3)), z=z - 1)

    def cylinder(self, cx, cy, z0, z1, r, n=48, ec=INK, lw=None, hatch=True):
        th = np.linspace(0, 2 * math.pi, n)
        lo = [(cx + r * math.cos(t), cy + r * math.sin(t), z0) for t in th]
        hi = [(cx + r * math.cos(t), cy + r * math.sin(t), z1) for t in th]
        self.poly(lo, fc=PAPER, ec=ec, lw=lw, z=2)
        for i in range(0, n, 6):
            self.line([lo[i], hi[i]], ec, lw, z=3)
        xs, ys = zip(*pts3(hi))
        self.ax.plot(xs, ys, color=ec, lw=self.lw if lw is None else lw, zorder=4)
        if hatch:
            self.hatch_ellipse(cx, cy, z1, r, ec)

    def hatch_ellipse(self, cx, cy, z, r, color=INK_SOFT, n=9):
        th = np.linspace(0, 2 * math.pi, 120)
        xs, ys = zip(*[P(cx + r * math.cos(t), cy + r * math.sin(t), z) for t in th])
        self.ax.plot(xs, ys, color=color, lw=0.5, ls=(0, (2, 3)), zorder=5)

    def axis3(self, o, ex, ey, ez, scale=1.0, labels=('X', 'Y', 'Z'), color=INK, fs=8.5, style='italic', bold=False):
        o = np.array(o, float)
        for vec, lab, off in ((ex, labels[0], 0.3), (ey, labels[1], 0.3), (ez, labels[2], 0.3)):
            v = np.array(vec, float) * scale
            tip = o + v
            p0 = P(*o)
            p1 = P(*tip)
            self.ax.annotate('', xy=p1, xytext=p0, zorder=6, arrowprops=dict(arrowstyle='-|>', color=color, lw=1.0, shrinkA=0, shrinkB=0))
            du, dv = Pdir(*v / np.linalg.norm(v) * off)
            self.ax.text(p1[0] + du, p1[1] + dv, lab, color=color, fontsize=fs, ha='center', va='center', style=style, zorder=7, fontweight='bold' if bold else 'normal')

    def arrow(self, p0, p1, color=INK, lw=None, head=7.0, z=6, ls='-'):
        a, b = (P(*p0), P(*p1))
        self.ax.annotate('', xy=b, xytext=a, zorder=z, arrowprops=dict(arrowstyle='-|>', color=color, lw=self.lw if lw is None else lw, shrinkA=0, shrinkB=0, ls=ls))

    def dim(self, p0, p1, text, offset=0.0, fs=8.0, color=INK, tick=0.12, side=None):
        a, b = (P(*p0), P(*p1))
        du, dv = (b[0] - a[0], b[1] - a[1])
        n = math.hypot(du, dv)
        if n < 1e-09:
            return
        nu, nv = (-dv / n, du / n)
        off = offset if offset else tick * 2.2
        A = (a[0] + nu * off, a[1] + nv * off)
        B = (b[0] + nu * off, b[1] + nv * off)
        self.ax.plot([a[0], A[0]], [a[1], A[1]], color=INK_SOFT, lw=0.55, zorder=5)
        self.ax.plot([b[0], B[0]], [b[1], B[1]], color=INK_SOFT, lw=0.55, zorder=5)
        self.ax.annotate('', xy=B, xytext=A, zorder=6, arrowprops=dict(arrowstyle='<|-|>', color=INK_SOFT, lw=0.7, shrinkA=0, shrinkB=0, mutation_scale=7))
        mx, my = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
        self.ax.text(mx + nu * 0.3, my + nv * 0.3, text, color=color, fontsize=fs, ha='center', va='center', style='italic', zorder=7)

    def label(self, p, text, fs=8.5, color=INK, style='italic', ha='center', va='center', rot=0.0, z=8, bold=False):
        x, y = P(*p)
        self.ax.text(x, y, text, color=color, fontsize=fs, ha=ha, va=va, style=style, rotation=rot, zorder=z, fontweight='bold' if bold else 'normal')

    def leader(self, p0, p1, text, fs=8.5, color=INK, style='italic', ha='center', va='center'):
        a, b = (P(*p0), P(*p1))
        self.ax.plot([a[0], b[0]], [a[1], b[1]], color=INK_SOFT, lw=0.6, zorder=6)
        self.ax.plot([b[0]], [b[1]], marker='o', ms=2.6, color=INK_SOFT, zorder=6)
        self.ax.text(b[0], b[1], text, color=color, fontsize=fs, ha=ha, va=va, style=style, zorder=7)

    def arc(self, centre, normal, radius, a0, a1, color=INK, lw=None, n=60, arrow=True, z=6):
        c = np.array(centre, float)
        nv = np.array(normal, float)
        m = np.linalg.norm(nv)
        if m < 1e-09:
            return
        nv = nv / m
        seed = np.array([1.0, 0.0, 0.0])
        if abs(np.dot(seed, nv)) > 0.9:
            seed = np.array([0.0, 1.0, 0.0])
        u = np.cross(seed, nv)
        u /= np.linalg.norm(u)
        v = np.cross(nv, u)
        seq = []
        for t in np.linspace(a0, a1, n):
            seq.append(tuple(c + radius * (math.cos(t) * u + math.sin(t) * v)))
        xs, ys = zip(*pts3(seq))
        self.ax.plot(xs, ys, color=color, lw=self.lw if lw is None else lw, zorder=z, solid_capstyle='round')
        if arrow:
            self.arrow(seq[-2], seq[-1], color=color, lw=lw, head=6, z=z + 1)

def paper_background(ax, seed=7, grain=0.03):
    rng = np.random.default_rng(seed)
    ax.set_facecolor(PAPER)
    ax.figure.patch.set_facecolor(PAPER)
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    h = max(4, int(200 * (y1 - y0) / max(x1 - x0, 1e-09)))
    w = max(4, int(h * (x1 - x0) / max(y1 - y0, 1e-09)))
    n = rng.normal(0.0, 1.0, (h, w))
    k = 5
    n = np.pad(n, k, mode='edge')
    n = sum((n[i:i + h, j:j + w] for i in range(2 * k + 1) for j in range(2 * k + 1)))
    n = (n - n.min()) / max(n.max() - n.min(), 1e-09)
    ax.imshow(n, extent=(x0, x1, y0, y1), aspect='auto', cmap='Greys', vmin=0.3, vmax=0.7, alpha=0.055, zorder=0, interpolation='bilinear')
    for s in ax.spines.values():
        s.set_visible(False)
