import math
import os
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Polygon, Rectangle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vintage import INK, INK_FAINT, INK_SOFT, PAPER, RUST, paper_background
INK_MID = '#5A4632'

def box(ax, x, y, w, h, label=None, fs=7.4, fc=PAPER, ec=INK, lw=0.9, radius=0.07):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=%f' % radius, fc=fc, ec=ec, lw=lw, zorder=5))
    if label:
        ax.text(x + w / 2, y + h / 2, label, ha='center', va='center', fontsize=fs, color=INK, style='italic', zorder=6, linespacing=1.35)

def arrow(ax, p0, p1, color=INK, lw=0.9, ms=7.0, ls='-', z=6):
    ax.annotate('', xy=p1, xytext=p0, zorder=z, arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, shrinkA=0, shrinkB=0, ls=ls, mutation_scale=ms))

def dim(ax, p0, p1, text, off=(0.0, 0.0), fs=6.8, color=INK_MID):
    ax.annotate('', xy=p1, xytext=p0, zorder=6, arrowprops=dict(arrowstyle='<|-|>', color=color, lw=0.65, shrinkA=0, shrinkB=0, mutation_scale=6))
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], text, ha='center', va='center', fontsize=fs, color=color, style='italic', zorder=7)

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'figures'
    fig, ax = plt.subplots(figsize=(7.7, 5.0))
    ax.set_aspect('equal')
    ax.axis('off')
    ax.add_patch(Rectangle((-6.95, -0.32), 1.6, 0.16, fc=PAPER, ec=INK, lw=1.0, zorder=4))
    ax.add_patch(Rectangle((-6.8, -1.3), 0.12, 1.0, fc=PAPER, ec=INK, lw=0.9, zorder=3))
    ax.add_patch(Rectangle((-6.46, -1.3), 0.96, 0.1, fc=PAPER, ec=INK, lw=0.9, zorder=3))
    box(ax, -6.8, -1.72, 1.24, 0.34, 'Arduino Uno', fs=7.0)
    ax.add_patch(Rectangle((-5.98, -0.16), 0.63, 1.3, fc=PAPER, ec=INK, lw=1.0, zorder=5))
    ax.add_patch(Rectangle((-5.98, -0.16), 0.63, 1.3, fc='none', ec=INK, lw=0.8, hatch='///', zorder=6))
    ax.add_patch(Rectangle((-6.42, 0.7), 0.44, 0.48, fc=PAPER, ec=INK, lw=0.9, zorder=7))
    ax.text(-6.2, 0.94, 'pan\nservo', ha='center', va='center', fontsize=6.2, color=INK, style='italic', zorder=8, linespacing=1.3)
    ax.add_patch(Rectangle((-5.7, 0.86), 0.44, 0.22, fc=PAPER, ec=INK, lw=0.9, zorder=7))
    ang = math.radians(-8.0)
    ca, sa = (math.cos(ang), math.sin(ang))

    def cam(dx, dy):
        return (-4.98 + ca * dx - sa * dy, 1.34 + sa * dx + ca * dy)
    body = [cam(-0.42, -0.3), cam(-0.42, 0.3), cam(0.92, 0.3), cam(0.92, -0.3)]
    ax.add_patch(Polygon(body, closed=True, fc=PAPER, ec=INK, lw=1.0, zorder=8))
    ax.plot([cam(0.92, -0.13)[0], cam(0.92, 0.13)[0]], [cam(0.92, -0.13)[1], cam(0.92, 0.13)[1]], color=INK, lw=1.4, zorder=9)
    ax.add_patch(Circle(cam(-0.42, -0.3), 0.05, fc=PAPER, ec=INK, lw=0.8, zorder=9))
    ax.text(cam(0.22, 0.3)[0], cam(0.22, 0.3)[1] + 0.2, 'Pixy 2', ha='center', va='bottom', fontsize=8.4, color=INK, style='italic', zorder=9)
    ax_y = cam(0.92, 0.0)[1]
    ax.plot([cam(0.92, 0.0)[0] + 0.04, 4.8], [ax_y, ax_y], color=INK_MID, lw=0.8, ls=(0, (7, 3, 1, 3)), zorder=4)
    ax.text(4.6, ax_y + 0.1, 'optical axis', ha='right', va='bottom', fontsize=7.2, color=INK_MID, style='italic', zorder=7)
    ax.add_patch(Rectangle((5.1, 0.34), 0.13, 2.1, fc=PAPER, ec=INK, lw=1.0, zorder=6))
    ax.add_patch(Rectangle((4.86, 1.0), 0.62, 0.58, fc='#EFE0B4', ec=INK, lw=1.0, zorder=7))
    ax.add_patch(Rectangle((4.86, 1.0), 0.62, 0.58, fc='none', ec=RUST, lw=0.7, ls=(0, (3, 2)), zorder=8))
    ax.text(5.17, 1.29, 'target', ha='center', va='center', fontsize=7.8, color=INK, style='italic', zorder=9)
    ax.text(5.17, 0.78, 'fixed in\nthe bench', ha='center', va='center', fontsize=6.6, color=INK_SOFT, style='italic', zorder=9, linespacing=1.3)
    ax.text(5.17, 0.1, 'signature 3', ha='center', va='center', fontsize=6.4, color=INK_SOFT, style='italic', zorder=9)
    dim(ax, (4.86, 0.46), (5.48, 0.46), '110 to 140 px', off=(0.0, -0.15), fs=6.6)
    ax.add_patch(Arc((-5.34, 0.86), 0.86, 0.6, theta1=200, theta2=330, color=INK, lw=0.9, zorder=9))
    arrow(ax, (-5.7, 0.6), (-5.56, 0.66), color=INK, lw=0.9)
    ax.text(-4.88, 0.52, 'tilt', ha='center', va='center', fontsize=7.8, color=INK, style='italic', zorder=9)
    ax.add_patch(Arc((-5.35, 1.06), 0.56, 0.56, theta1=25, theta2=150, color=INK, lw=0.9, zorder=9))
    ax.text(-5.02, 1.34, 'pan', ha='left', va='center', fontsize=7.8, color=INK, style='italic', zorder=9)
    ix, iy, iw, ih = (-6.95, -3.3, 2.3, 1.52)
    ax.add_patch(Rectangle((ix, iy), iw, ih, fc=PAPER, ec=INK, lw=1.0, zorder=6))
    cx, cy = (ix + iw / 2, iy + ih / 2)
    ax.plot([cx - 0.13, cx + 0.13], [cy, cy], color=INK_MID, lw=0.7, zorder=7)
    ax.plot([cx, cx], [cy - 0.13, cy + 0.13], color=INK_MID, lw=0.7, zorder=7)
    ax.text(cx, cy - 0.17, 'image centre', ha='center', va='top', fontsize=6.4, color=INK_MID, style='italic', zorder=8)
    bx, by = (cx + 0.56, cy + 0.26)
    ax.add_patch(Rectangle((bx - 0.24, by - 0.15), 0.48, 0.3, fc='#EFE0B4', ec=RUST, lw=0.9, zorder=8))
    arrow(ax, (cx, cy), (bx, by), color=RUST, lw=0.9)
    ax.text(bx - 0.02, by + 0.3, '$e_{meas}$', ha='center', va='bottom', fontsize=8.4, color=RUST, zorder=9)
    ax.text(ix + iw / 2, iy + 0.1, 'the image plane, 316 x 208', ha='center', va='bottom', fontsize=6.8, color=INK_SOFT, style='italic', zorder=8)
    y0 = -3.06
    x = -4.32
    centres = []
    for lab in ('centroid from\nthe camera', 'sum with\nthe bias', 'controller', 'servo\ncommand'):
        w = 1.16
        box(ax, x, y0, w, 0.6, lab, fs=6.4)
        centres.append(x + w / 2)
        if centres[:-1]:
            arrow(ax, (x - 0.26, y0 + 0.3), (x, y0 + 0.3), color=INK, lw=0.9)
        x += w + 0.26
    arrow(ax, (centres[1], y0 + 0.74), (centres[1], y0 + 0.6), color=RUST, lw=0.9)
    ax.text(centres[1] + 0.1, y0 + 0.8, '$b$', ha='left', va='center', fontsize=8.4, color=RUST, zorder=9)
    ax.text(centres[1] + 0.26, y0 + 0.8, 'injected in software', ha='left', va='center', fontsize=6.4, color=RUST, style='italic', zorder=9)
    arrow(ax, (centres[-1] + 0.52, y0 + 0.3), (centres[-1] + 0.52, -1.42), color=INK_MID, lw=0.8)
    arrow(ax, (centres[-1] + 0.52, -1.42), (-5.36, -1.42), color=INK_MID, lw=0.8)
    arrow(ax, (-5.36, -1.42), (-5.36, 0.72), color=INK_MID, lw=0.8)
    ax.text(-2.55, -1.52, '$e_{ctrl}=e_{meas}+b$', ha='center', va='top', fontsize=8.4, color=INK_MID, zorder=9)
    ax.set_xlim(-7.25, 6.05)
    ax.set_ylim(-3.6, 2.55)
    paper_background(ax, seed=23, grain=0.012)
    for inset, lw in ((0.0, 1.2), (0.01, 0.5)):
        ax.add_patch(Rectangle((inset, inset), 1 - 2 * inset, 1 - 2 * inset, transform=ax.transAxes, fill=False, ec=INK, lw=lw, zorder=20, alpha=0.75))
    fig.patch.set_facecolor(PAPER)
    fig.subplots_adjust(left=0.012, right=0.988, top=0.988, bottom=0.012)
    os.makedirs(out, exist_ok=True)
    fig.savefig(os.path.join(out, 'fig_bench_vintage.pdf'), facecolor=PAPER)
    fig.savefig(os.path.join(out, 'fig_bench_vintage.png'), dpi=240, facecolor=PAPER)
    print('saved fig_bench_vintage.pdf')
if __name__ == '__main__':
    main()
