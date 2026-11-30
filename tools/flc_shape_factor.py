import numpy as np
EMAX = 104.0
DMAX = 8.0
K1 = 0.391
D = 1.1
SHAPE = np.array([[1.5, 0.6, 2.4], [1.35, 0.3, 1.35], [2.4, 0.6, 1.5]])

def tri(x, a, b, c):
    if x <= a or x >= c:
        return 0.0
    if x == b:
        return 1.0
    if x < b:
        return (x - a) / (b - a)
    return (c - x) / (c - b)

def memberships(x):
    return np.array([tri(x, -1.4, -0.7, 0.0), tri(x, -0.7, 0.0, 0.7), tri(x, 0.0, 0.7, 1.4)])

def S(e, de):
    en = max(-1.0, min(1.0, e / EMAX))
    dn = max(-1.0, min(1.0, de / DMAX))
    we = memberships(en)
    wd = memberships(dn)
    sumW = we.sum() * wd.sum()
    if sumW < 1e-06:
        return 0.0
    sw = float(we @ SHAPE @ wd)
    return sw / sumW
if __name__ == '__main__':
    es = [-72, -48, -24, -8, 0, 8, 24, 48, 72]
    des = [-8, -4, -2, 0, 2, 4, 8]
    print('S(e,de), eMax=%.0f dMax=%.0f' % (EMAX, DMAX))
    print('  e\\de ' + ' '.join(('%6d' % d for d in des)))
    for e in es:
        print('%6d ' % e + ' '.join(('%6.2f' % S(e, d) for d in des)))
    print()
    print('D*S, servo units per px/frame')
    print('  e\\de ' + ' '.join(('%6d' % d for d in des)))
    for e in es:
        print('%6d ' % e + ' '.join(('%6.2f' % (D * S(e, d)) for d in des)))
    g = np.linspace(-1, 1, 201)
    vals = [S(e * EMAX, d * DMAX) for e in g for d in g]
    print()
    print('S range over the clamped input square: %.2f to %.2f' % (min(vals), max(vals)))
