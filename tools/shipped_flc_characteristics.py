def mf_tri(x, a, b, c):
    if x <= a or x >= c:
        return 0.0
    if x == b:
        return 1.0
    if x < b:
        return (x - a) / (b - a)
    return (c - x) / (c - b)

def v1_out(e, de):
    eNeg = mf_tri(e, -320, -160, 0)
    eZero = mf_tri(e, -160, 0, 160)
    ePos = mf_tri(e, 0, 160, 320)
    dNeg = mf_tri(de, -200, -100, 0)
    dZero = mf_tri(de, -100, 0, 100)
    dPos = mf_tri(de, 0, 100, 200)
    w1, z1 = (eNeg * dNeg, -0.8 * e - 0.2 * de)
    w2, z2 = (eNeg * dZero, -0.9 * e)
    w3, z3 = (eNeg * dPos, -0.7 * e - 0.3 * de)
    w4, z4 = (eZero * dNeg, -0.2 * de)
    w5, z5 = (eZero * dZero, 0.0)
    w6, z6 = (eZero * dPos, -0.2 * de)
    w7, z7 = (ePos * dNeg, -0.7 * e - 0.3 * de)
    w8, z8 = (ePos * dZero, -0.9 * e)
    w9, z9 = (ePos * dPos, -0.8 * e - 0.2 * de)
    w = w1 + w2 + w3 + w4 + w5 + w6 + w7 + w8 + w9
    if w < 1e-06:
        return 0
    return -int((w1 * z1 + w2 * z2 + w3 * z3 + w4 * z4 + w5 * z5 + w6 * z6 + w7 * z7 + w8 * z8 + w9 * z9) / w)
if __name__ == '__main__':
    print('static characteristic at de = 0')
    for e in [0, 2, 4, 8, 13, 14, 20, 40, 60, 80, 100, 120, 160, 200]:
        print('  e = %4d -> out = %4d' % (e, v1_out(e, 0)))
    print()
    print('integer output at a small error and a range of rates')
    for e in (0, 20, 40, 60):
        row = []
        for de in (0, 1, 2, 4, 8, 16):
            row.append('de=%3d:%4d' % (de, v1_out(e, de)))
        print('  e = %3d  ' % e + '  '.join(row))
    print()
    for e in (0, 20, 40, 60, 80):
        de = 1
        while de < 200 and v1_out(e, de) == v1_out(e, 0):
            de += 1
        print('  at e = %3d the rate term first changes the integer output at de = %3d px/frame' % (e, de))
    e = 1
    while e < 320 and v1_out(e, 0) == 0:
        e += 1
    print()
    print('smallest error giving a non-zero integer output at de = 0:', e, 'px')
