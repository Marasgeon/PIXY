import os
import subprocess
import sys
import urllib.request
import numpy as np
from PIL import Image
from scipy import ndimage
BASE_URL = 'https://raw.githubusercontent.com/charmedlabs/pixy2/master/documents/pantilt/'
FILES = ['pantilt_base2.scad', 'pantilt_body2.scad']
SIZE = (1800, 1350)
CENTRE = (1.67, 4.0, 1.25)
DIST = 150.0
MODULE = {'base': 'plate', 'body': 'body'}
INK = '#17242b'
ACC = '#a83f24'
LEAD = '#8a8f93'
BASE_A = {'pan servo shaft hole': (814, 730), 'pan servo mounting holes': (667, 704), 'Pixy 2 mounting hole': (830, 1006)}
BODY_A = {'Pixy 2 mounting hole': (1398, 501), 'pan servo pocket': (742, 611), 'pan axis': (903, 575)}
LABELS = {'base': [('pan servo shaft hole', 'pan servo\nshaft hole', (-170, -110), 'right'), ('pan servo mounting holes', 'servo mounting\nholes', (-250, 60), 'right'), ('Pixy 2 mounting hole', 'Pixy 2 mounting\nholes', (120, 140), 'left')], 'body': [('Pixy 2 mounting hole', 'Pixy 2 mounting\nholes', (-40, -150), 'center'), ('pan servo pocket', 'pan servo pocket', (-230, -130), 'right'), ('pan axis', 'pan axis', (-170, 130), 'right')]}

def fetch(work):
    for name in FILES:
        path = os.path.join(work, name)
        if not os.path.exists(path):
            url = BASE_URL + name
            print('  fetching %s' % url)
            urllib.request.urlretrieve(url, path)
    return os.path.abspath(work)

def camera():
    import math
    rx, rz = (math.radians(55.0), math.radians(25.0))
    dx = math.sin(rx) * math.sin(rz)
    dy = -math.sin(rx) * math.cos(rz)
    dz = math.cos(rx)
    e = (CENTRE[0] + DIST * dx, CENTRE[1] + DIST * dy, CENTRE[2] + DIST * dz)
    return '%.3f,%.3f,%.3f,%.3f,%.3f,%.3f' % (e + CENTRE)

def render(work, part, out_png):
    scad = os.path.join(work, 'probe_%s.scad' % part)
    with open(scad, 'w') as fh:
        fh.write('use <%s>\n%s();\n' % (FILES[0] if part == 'base' else FILES[1], MODULE[part]))
    cmd = ['openscad', '-o', out_png, '--imgsize=%d,%d' % SIZE, '--projection=ortho', '--camera=' + camera(), '--colorscheme=Tomorrow', '--render=true', scad]
    subprocess.run(cmd, check=True, capture_output=True, timeout=900)

def load(path):
    im = Image.open(path).convert('RGB')
    a = np.array(im).astype(int)
    lum = a.sum(axis=2)
    ys, xs = np.where(lum < 735)
    pad = 26
    box = (max(0, xs.min() - pad), max(0, ys.min() - pad), min(a.shape[1], xs.max() + pad), min(a.shape[0], ys.max() + pad))
    im = im.crop(box).convert('RGBA')
    a = np.array(im)
    lum = a[:, :, :3].astype(int).sum(axis=2)
    a[:, :, 3] = np.where(lum > 735, 0, 255)
    return (a, box)

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'figures'
    work = os.path.abspath(os.environ.get('PIXY_CAD_DIR', '/tmp/pixy_pantilt_cad'))
    os.makedirs(work, exist_ok=True)
    work = fetch(work)
    os.makedirs(out, exist_ok=True)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(7.5, 3.9))
    fig.patch.set_facecolor('white')
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.05], wspace=0.1, left=0.005, right=0.995, top=0.9, bottom=0.01)
    for k, (part, title) in enumerate((('base', '(a)  base plate, 53.34 $\\times$ 58.0 $\\times$ 2.5 mm'), ('body', '(b)  pan-tilt body, 3.2 mm thick'))):
        png = os.path.join(work, 'clean_%s.png' % part)
        render(work, part, png)
        arr, box = load(png)
        h, w = arr.shape[:2]
        ax = fig.add_subplot(gs[0, k])
        ax.imshow(arr, extent=(0, w, h, 0), interpolation='lanczos', zorder=2)
        anchors = BASE_A if part == 'base' else BODY_A
        for key, text, (dx, dy), ha in LABELS[part]:
            x, y = anchors[key]
            x -= box[0]
            y -= box[1]
            ax.annotate(text, xy=(x, y), xytext=(x + dx, y + dy), fontsize=7.6, color=INK, ha=ha, va='center', zorder=6, linespacing=1.35, arrowprops=dict(arrowstyle='-', color=LEAD, lw=0.8, shrinkA=2, shrinkB=3, connectionstyle='arc3,rad=0.08'))
            ax.plot([x], [y], marker='o', ms=4.0, mfc=ACC, mec='white', mew=0.7, zorder=7)
        ax.set_title(title, fontsize=8.8, color=INK, pad=7)
        ax.set_xlim(-300 if part == 'base' else -250, w + (170 if part == 'base' else 190))
        ax.set_ylim(h + 40, -190 if part == 'body' else -40)
        ax.set_axis_off()
    fig.savefig(os.path.join(out, 'fig_pantilt_cad.pdf'), facecolor='white')
    fig.savefig(os.path.join(out, 'fig_pantilt_cad.png'), dpi=250, facecolor='white')
    print('saved fig_pantilt_cad.pdf')
if __name__ == '__main__':
    main()
