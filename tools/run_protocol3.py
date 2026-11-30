import argparse
import datetime
import itertools
import re
import select
import statistics
import sys
import time
try:
    import serial
    from serial.tools import list_ports
except ImportError:
    sys.exit('pyserial is required:  sudo apt install python3-serial')

def pick_port():
    for p in list_ports.comports():
        if p.device.startswith('/dev/ttyACM') or p.device.startswith('/dev/ttyUSB'):
            return p.device
    return '/dev/ttyACM0'

class Board:

    def __init__(self, port, baud, logpath):
        self.ser = serial.Serial()
        self.ser.port = port
        self.ser.baudrate = baud
        self.ser.timeout = 0
        self.ser.open()
        self.log = open(logpath, 'w', buffering=1, errors='replace')
        self.keys = open(logpath + '.keys', 'w', buffering=1, errors='replace')
        self.buf = ''
        self.recent = []
        self._linebuf = ''
        self.keys.write('# protocol run %s  port=%s baud=%d\n' % (datetime.datetime.now().isoformat(timespec='seconds'), port, baud))

    def _read(self, timeout=0.1):
        r, _, _ = select.select([self.ser], [], [], timeout)
        if self.ser in r:
            data = self.ser.read(self.ser.in_waiting or 1)
            if data:
                text = data.decode('utf-8', 'replace')
                self.log.write(text)
                self.buf += text
                if len(self.buf) > 300000:
                    self.buf = self.buf[-100000:]
                self._linebuf += text
                while '\n' in self._linebuf:
                    line, self._linebuf = self._linebuf.split('\n', 1)
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    p = line.split(',')
                    if len(p) < 13:
                        continue
                    try:
                        self.recent.append((int(p[1]), int(p[3]), int(p[6])))
                    except ValueError:
                        continue
                    if len(self.recent) > 64:
                        del self.recent[:-64]
                return text
        return ''

    def send(self, key):
        self.keys.write('%s  SENT %r\n' % (datetime.datetime.now().isoformat(timespec='seconds'), key))
        self.ser.write((key + '\n').encode())
        self.ser.flush()

    def note(self, text):
        stamp = datetime.datetime.now().isoformat(timespec='seconds')
        self.keys.write('%s  NOTE %s\n' % (stamp, text))
        self.log.write('# NOTE %s\n' % text)
        self.log.flush()
        print('  # ' + text)

    def wait_for(self, pattern, timeout):
        rx = re.compile(pattern)
        t0 = time.time()
        while time.time() - t0 < timeout:
            m = rx.search(self.buf)
            if m:
                self.buf = self.buf[m.end():]
                return m
            self._read(0.1)
        return None

    def wait_collect(self, pattern, timeout):
        rx = re.compile(pattern)
        t0 = time.time()
        while time.time() - t0 < timeout:
            m = rx.search(self.buf)
            if m:
                text = self.buf[:m.end()]
                self.buf = self.buf[m.end():]
                return text
            self._read(0.1)
        return None

    def pump(self, seconds):
        t0 = time.time()
        while time.time() - t0 < seconds:
            self._read(0.1)

    def drain(self, seconds=0.2):
        self.pump(seconds)
        self.buf = ''

    def close(self):
        self.keys.write('# protocol end %s\n' % datetime.datetime.now().isoformat(timespec='seconds'))
        self.log.close()
        self.keys.close()
        self.ser.close()
ECHO_WINDOW = 0.45
DRAIN = 0.15

def _last_echo(brd, pattern, window=ECHO_WINDOW):
    rx = re.compile(pattern)
    deadline = time.time() + window
    last = None
    while time.time() < deadline:
        brd._read(0.05)
        ms = list(rx.finditer(brd.buf))
        if ms:
            last = ms[-1]
    brd.buf = ''
    return last

def _press(brd, key, pattern, window=ECHO_WINDOW):
    brd.drain(DRAIN)
    brd.send(key)
    return _last_echo(brd, pattern, window)

def _cycle(brd, key, pattern, want, tol, tries=12):
    for _ in range(tries):
        m = _press(brd, key, pattern)
        if m is None:
            continue
        try:
            got = float(m.group(1))
        except (IndexError, ValueError):
            continue
        if abs(got - want) <= tol:
            return True
    return False

def _toggle(brd, key, pattern, want, want_to_text, tries=8):
    for _ in range(tries):
        m = _press(brd, key, pattern)
        if m is not None and m.group(1).lower() == want_to_text(want):
            return True
    return False

def set_step_size(brd, want):
    for _ in range(7):
        m = _press(brd, 'b', '# step size = (\\d+) px')
        if m and int(m.group(1)) == want:
            return True
    return False

def set_mode(brd, mode):
    m = _press(brd, str(mode), '# mode (\\d+) ')
    return m is not None and int(m.group(1)) == mode

def set_axis(brd, axis):
    return _toggle(brd, 'x', '# bias axis = (\\w+)', axis, lambda a: a)

def set_window(brd, seconds):
    want = int(round(seconds * 1000))
    for _ in range(8):
        m = _press(brd, 'w', '# step window = (\\d+) ms')
        if m and int(m.group(1)) == want:
            return True
    return False

def set_pid_p(brd, p):
    return _cycle(brd, 'g', '# PID gains: P=(\\d+) D=', p, 0.5)

def set_pid_d(brd, d):
    return _cycle(brd, 'v', '# PID gains: P=\\d+ D=(\\d+)', d, 0.5)

def set_pid_i(brd, i):
    return _cycle(brd, 'I', '# PID gains: .* I=(\\d+) F=', i, 0.5)

def set_k1(brd, k1):
    return _cycle(brd, 'k', '# FLC tuning: K1=([0-9.]+)', k1, 0.005)

def set_dg(brd, dg):
    return _cycle(brd, 'j', '# FLC tuning: K1=[0-9.]+ D=([0-9.]+)', dg, 0.005)

def set_ki(brd, ki):
    return _cycle(brd, 'i', '# FLC tuning: .* Ki=([0-9.]+)', ki, 0.0005)

def set_da(brd, da):
    return _cycle(brd, 'f', '# FLC tuning: .* Da=([0-9.]+)', da, 0.02)

def set_dmax(brd, dmax):
    return _cycle(brd, 'y', '# FLC tuning: .* dMax=([0-9.]+)', dmax, 0.05, tries=6)

def set_ramp_rate(brd, rate):
    return _cycle(brd, 'T', '# ramp rate = ([0-9.]+) px/s', rate, 0.05, tries=6)

def spread(brd, axis, n=48):
    idx = 1 if axis == 'pan' else 2
    tail = brd.recent[-n:]
    e = [t[idx] for t in tail]
    if len(e) < 12:
        return (None, None, None, len(tail))
    pairs = []
    used = []
    for i in range(1, len(e)):
        d = abs(e[i] - e[i - 1])
        if d > SETTLE_DPX:
            continue
        if i >= 2 and abs(e[i - 1] - e[i - 2]) > SETTLE_DPX:
            continue
        if i + 1 < len(e) and abs(e[i + 1] - e[i]) > SETTLE_DPX:
            continue
        pairs.append(d)
        used.append(e[i])
    if len(pairs) < 10:
        return (None, None, None, len(tail))
    pairs.sort()
    ab = sorted((abs(x) for x in used))
    pc = lambda v: v[int(0.9 * (len(v) - 1))]
    return (statistics.median(used), pc(pairs), pc(ab), len(pairs))
SETTLE_DPX = 2

def wait_quiet(brd, axis, timeout=5.0, max_err=4.0, n=16):
    idx = 1 if axis == 'pan' else 2
    t0 = time.time()
    while time.time() - t0 < timeout:
        brd._read(0.2)
        tail = brd.recent[-n:]
        if len(tail) == n:
            e = [t[idx] for t in tail]
            de = sorted((abs(e[k] - e[k - 1]) for k in range(1, n)))
            if de[len(de) // 2] <= SETTLE_DPX and max(e) - min(e) <= 3 * max_err:
                return sorted((abs(x) for x in e))[n // 2]
    return None

def wait_quiet_clear(brd, axis, timeout=6.0, max_err=4.0):
    m = wait_quiet(brd, axis, timeout, max_err)
    if m is not None:
        return m
    brd.send('0')
    brd.pump(0.25)
    brd.send('r')
    brd.pump(0.3)
    brd.recent.clear()
    return wait_quiet(brd, axis, timeout, max_err)

def preflight(brd, seconds, max_err, max_drop):
    brd.send('1')
    brd.wait_for('# mode 1 ', 3.0)
    brd.send('r')
    brd.pump(0.2)
    brd.recent.clear()
    brd.buf = ''
    brd.send('d')
    dg = brd.wait_collect('# blocks sigmap=0x[0-9a-fA-F]+: n=\\d+', 4.0)
    nb = None
    sig = None
    if dg:
        m = re.search('# frame \\d+x\\d+\\s+target sigmap=0x([0-9a-fA-F]+)', dg)
        if m:
            sig = int(m.group(1), 16)
        m = re.search('# blocks sigmap=0x[0-9a-fA-F]+: n=(\\d+)', dg)
        if m:
            nb = int(m.group(1))
    brd.sigmap = sig
    wait_quiet(brd, 'tilt', 3.0, max_err=8.0)
    brd.pump(1.5)
    brd.recent.clear()
    brd.pump(seconds)
    brd.send('p')
    text = brd.wait_collect('# loopHz=[0-9.]+[^\\n]*', 3.0)
    if not text:
        return (None, None, 'no summary received', None, None)
    mt = re.search('^# tilt,\\d+,([0-9.]+),', text, re.M)
    mp = re.search('^# pan,\\d+,([0-9.]+),', text, re.M)
    l = re.search('^# lost=(\\d+) frames', text, re.M)
    if mt is None or l is None:
        return (None, None, 'summary is missing the tilt/lost line', None, None)
    tilt = float(mt.group(1))
    pan = float(mp.group(1)) if mp else 0.0
    lost = int(l.group(1))
    off, jit, ab, _n = spread(brd, 'tilt', 48)
    if jit is None:
        jit = 99.0
    if off is None:
        off = 0.0
    if nb is not None and nb > 1:
        return (tilt, lost, '%d blobs carry the target signature: the sketch follows whichever one the firmware lists first, so the error jumps between them. Leave exactly one in view' % nb, jit, nb)
    if nb == 0:
        return (tilt, lost, 'no blob with the target signature', jit, nb)
    if jit > max_err:
        return (tilt, lost, 'tilt detection noise %.1f px/frame > %.1f: the scene is too dark or the blob is not being tracked cleanly (aim, focus, lighting)' % (jit, max_err), jit, nb)
    if abs(off) > 4 * max_err:
        return (tilt, lost, 'tilt resting offset %+.1f px: the rig is not pointing at the target' % off, jit, nb)
    _poff, pjit, _pab, _pn = spread(brd, 'pan', 48)
    if pjit is not None and jit > 0 and (pjit > 3.0 * jit + 1.0):
        return (tilt, lost, 'pan noise %.1f px/frame is far worse than tilt %.1f: the rig is not square to the target or the blob is clipped at the frame edge' % (pjit, jit), jit, nb)
    if lost > max_drop:
        return (tilt, lost, '%d dropped frames > %d: detection is unreliable (lighting/contrast)' % (lost, max_drop), jit, nb)
    return (tilt, lost, None, jit, nb)

def apply_tuning(brd, mode, t):
    ok = True
    if mode in (1, 5, 6):
        if t.get('p') is not None and (not set_pid_p(brd, t['p'])):
            print("  ! PID P %.0f not reachable with the 'g' cycle" % t['p'])
            ok = False
        if t.get('d') is not None and (not set_pid_d(brd, t['d'])):
            print("  ! PID D %.0f not reachable with the 'v' cycle" % t['d'])
            ok = False
        if mode == 5 and t.get('pi') is not None and (not set_pid_i(brd, t['pi'])):
            print("  ! PID I %.0f not reachable with the 'I' cycle" % t['pi'])
            ok = False
    elif mode in (2, 3, 4):
        if t.get('dmax') is not None and (not set_dmax(brd, t['dmax'])):
            print("  ! FLC dMax %.1f not reachable with the 'y' cycle" % t['dmax'])
            ok = False
        if mode == 2:
            return ok
        if t.get('k1') is not None and (not set_k1(brd, t['k1'])):
            print("  ! FLC K1 %.3f not reachable with the 'k' cycle" % t['k1'])
            ok = False
        if t.get('dg') is not None and (not set_dg(brd, t['dg'])):
            print("  ! FLC D %.3f not reachable with the 'j' cycle" % t['dg'])
            ok = False
        if mode == 4 and t.get('ki') is not None and (not set_ki(brd, t['ki'])):
            print("  ! FLC Ki %.4f not reachable with the 'i' cycle" % t['ki'])
            ok = False
        if mode == 4 and t.get('da') is not None and (not set_da(brd, t['da'])):
            print("  ! FLC Da %.2f not reachable with the 'f' cycle" % t['da'])
            ok = False
    return ok

def tunings_for(mode, args):
    if mode in (1, 5, 6):
        ps = args.p or [None]
        ds = args.d or [None]
        if mode == 5:
            pis = args.pi or [64]
            return [{'p': p, 'd': d, 'pi': pi} for p, d, pi in itertools.product(ps, ds, pis)]
        if mode == 6:
            return [{'p': p, 'd': d, 'frac': 1} for p, d in itertools.product(ps, ds)]
        return [{'p': p, 'd': d} for p, d in itertools.product(ps, ds)]
    if mode == 2:
        dms = args.dmax or [None]
        return [{'dmax': d} for d in dms]
    k1s = args.k1 or [None]
    dgs = args.dg or [None]
    if mode == 4:
        kis = args.ki or [None]
    else:
        kis = [None]
    das = args.da if mode == 4 and args.da else [None]
    dms = args.dmax or [None]
    out = []
    for k1, dg, ki, da in itertools.product(k1s, dgs, kis, das):
        for dm in dms:
            out.append({'k1': k1, 'dg': dg, 'ki': ki, 'da': da, 'dmax': dm})
    return out

def tag_for(t):
    parts = []
    if t.get('p') is not None:
        parts.append('P=%.0f' % t['p'])
    if t.get('d') is not None:
        parts.append('D=%.0f' % t['d'])
    if t.get('pi') is not None:
        parts.append('Pi=%.0f' % t['pi'])
    if t.get('frac') is not None:
        parts.append('Frac=%d' % t['frac'])
    if t.get('k1') is not None:
        parts.append('K1=%.3f' % t['k1'])
    if t.get('dg') is not None:
        parts.append('Dg=%.3f' % t['dg'])
    if t.get('ki') is not None:
        parts.append('Ki=%.4f' % t['ki'])
    if t.get('da') is not None:
        parts.append('Da=%.2f' % t['da'])
    if t.get('dmax') is not None:
        parts.append('dMax=%.0f' % t['dmax'])
    return ' '.join(parts)

class BenchState(object):

    def __init__(self):
        self.mode = None
        self.tune = None
        self.axis = None
        self.step = None
        self.rate = None

    def apply(self, brd, mode, t, axis):
        ok = True
        key = (mode, tuple(sorted(((k, v) for k, v in t.items() if v is not None))))
        if self.mode != mode:
            if set_mode(brd, mode):
                self.mode = mode
            else:
                print('  ! mode %d not confirmed' % mode)
                ok = False
        if self.tune != key:
            if apply_tuning(brd, mode, t):
                self.tune = key
            else:
                print('  ! a gain echo did not match; this run is mislabelled')
                ok = False
        if self.axis != axis:
            if set_axis(brd, axis):
                self.axis = axis
            else:
                print('  ! axis %s not confirmed' % axis)
                ok = False
        return ok

def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('logfile', nargs='?', default=time.strftime('g4_%Y%m%d_%H%M%S.log'))
    ap.add_argument('--port', default=None)
    ap.add_argument('--baud', type=int, default=115200)
    ap.add_argument('--modes', default='1,4', help='controllers: 1 PID, 2 FLC v1, 3 FLC v2, 4 FLC v3, 5 PID+I, 6 PID+frac')
    ap.add_argument('--p', default='', help='PID P values to sweep (modes 1,5,6)')
    ap.add_argument('--d', default='', help='PID D values to sweep (modes 1,5,6)')
    ap.add_argument('--pi', default='', help='PID integral gain values for mode 5 (16/32/64/128)')
    ap.add_argument('--k1', default='', help='FLC K1 values to sweep (modes 3,4)')
    ap.add_argument('--dg', default='', help='FLC D values to sweep (modes 3,4)')
    ap.add_argument('--ki', default='', help='FLC v3 Ki values to sweep')
    ap.add_argument('--da', default='', help='FLC v3 de-filter values to sweep')
    ap.add_argument('--dmax', default='', help='FLC derivative range (px/frame): 20/8/4/2')
    ap.add_argument('--steps', default='20,40,60', help='step sizes in px, from 10/20/40/60/80/100')
    ap.add_argument('--repeats', type=int, default=3)
    ap.add_argument('--axis', default='tilt', choices=['tilt', 'pan'])
    ap.add_argument('--window', type=float, default=1.5, help='step observation window in s: 1.0/1.5/2.0/3.0')
    ap.add_argument('--settle', type=float, default=0.0, help='seconds per step after arming (0 = window + 0.5)')
    ap.add_argument('--gap', type=float, default=0.6, help='seconds between runs')
    ap.add_argument('--no-steps', action='store_true', help='skip the step jobs (ramp-only session)')
    ap.add_argument('--ramp', default='', help='comma list of ramp rates in px/s, e.g. 20,40')
    ap.add_argument('--ramp-modes', default='', help='controllers for the ramp jobs (default = --modes)')
    ap.add_argument('--ramp-reps', type=int, default=2)
    ap.add_argument('--preflight', type=float, default=4.0, help='seconds of free tracking to validate the bench (0 = skip)')
    ap.add_argument('--max-err', type=float, default=2.0, help='pre-flight gate on the detection noise, px/frame (clean bench 0-1, dim bench 3-6)')
    ap.add_argument('--health', type=float, default=2.0, help='re-check the detection noise between cells, px/frame; abort after 3 failures')
    ap.add_argument('--max-drop', type=int, default=0)
    ap.add_argument('--force', action='store_true')
    args = ap.parse_args(argv)
    modes = [int(x) for x in args.modes.split(',') if x.strip()]
    ramp_modes = [int(x) for x in args.ramp_modes.split(',') if x.strip()] or modes
    steps = [int(x) for x in args.steps.split(',') if x.strip()]
    args.p = [int(x) for x in args.p.split(',') if x.strip()]
    args.d = [int(x) for x in args.d.split(',') if x.strip()]
    args.pi = [int(x) for x in args.pi.split(',') if x.strip()]
    args.k1 = [float(x) for x in args.k1.split(',') if x.strip()]
    args.dg = [float(x) for x in args.dg.split(',') if x.strip()]
    args.ki = [float(x) for x in args.ki.split(',') if x.strip()]
    args.da = [float(x) for x in args.da.split(',') if x.strip()]
    args.dmax = [float(x) for x in args.dmax.split(',') if x.strip()]
    ramps = [float(x) for x in args.ramp.split(',') if x.strip()]
    settle = args.settle if args.settle > 0 else args.window + 0.5
    jobs = []
    if not args.no_steps:
        for mode in modes:
            for t in tunings_for(mode, args):
                for step in steps:
                    for rep in range(args.repeats):
                        jobs.append(('step', mode, t, step, rep))
    for mode in ramp_modes:
        for t in tunings_for(mode, args):
            for rate in ramps:
                for rep in range(args.ramp_reps):
                    jobs.append(('ramp', mode, t, rate, rep))
    if not jobs:
        sys.exit('nothing to do: give --steps or --ramp')
    est = 0.0
    for kind, _, _, size, _ in jobs:
        est += settle + args.gap if kind == 'step' else 2 * 85.0 / size + 3.0
    brd = Board(args.port or pick_port(), args.baud, args.logfile)
    print('waiting for the sketch to start ...')
    if brd.wait_for('# Pixy2 PID vs FLC bench harness', 12.0) is None:
        brd.close()
        sys.exit('no startup banner: is the generation-4 sketch flashed?')
    m = brd.wait_for('# pidchk: (\\d+) samples, (\\d+)([^\\n]*)', 5.0)
    if m is None:
        print('  ! no pidchk line: cannot confirm TunablePid == PIDLoop')
    elif int(m.group(2)) != 0:
        brd.close()
        sys.exit('pidchk MISMATCH: the tunable PID is not the stock PIDLoop; refusing to produce PID numbers')
    else:
        print('  # pidchk ok (%s samples identical to PIDLoop)' % m.group(1))
    m = brd.wait_for('# selftest (PASS|FAIL)[^\\n]*', 5.0)
    if m is None or m.group(1) != 'PASS':
        brd.close()
        sys.exit('sign self-test did not PASS; the servo direction is wrong for at least one controller')
    print('  # selftest PASS')
    if brd.wait_for('# frame (\\d+)x(\\d+)', 8.0) is None:
        brd.close()
        sys.exit('no frame line: camera init failed?')
    print('waiting for the target (up to 15 s) ...')
    deadline = time.time() + 15.0
    tracking = False
    while time.time() < deadline:
        brd.pump(0.5)
        if re.search('^\\d+,\\d+,\\d+,', brd.buf, re.M):
            tracking = True
            break
    if not tracking and (not args.force):
        brd.close()
        sys.exit('camera is not tracking: point it at the target (or --force to test the sequencing with no data).')
    if not args.force and args.preflight > 0:
        print('pre-flight: %.0f s free tracking (PID, no step) ...' % args.preflight)
        mean, lost, why, noise, nblob = preflight(brd, args.preflight, args.max_err, args.max_drop)
        if why:
            brd.note('pre-flight FAILED: ' + why)
            brd.close()
            sys.exit('pre-flight failed: %s\nFix the bench and re-run.' % why)
        _o2, _j2, _a2, _ = spread(brd, 'tilt', 48)
        brd.note('pre-flight ok: sigmap=0x%X tilt noise %.2f px/frame, resting offset %+.2f px, mean|e| %.2f px, blobs=%s, lost = %d frames' % (getattr(brd, 'sigmap', 0) or 0, noise, _o2 if _o2 is not None else 0.0, mean, nblob if nblob is not None else '?', lost))
    st = BenchState()
    if not set_axis(brd, args.axis):
        print('  ! axis %s not confirmed' % args.axis)
    else:
        st.axis = args.axis
    if not set_window(brd, args.window):
        print('  ! window %.1f s not confirmed' % args.window)
    print('%d jobs, about %.1f min' % (len(jobs), est / 60.0))
    done = 0
    skipped = []
    for kind, mode, t, size, rep in jobs:
        tag = 'mode %d' % mode
        extra = tag_for(t)
        if extra:
            tag += '  ' + extra
        if not st.apply(brd, mode, t, args.axis):
            print("  ! settings not confirmed: SKIPPING this job. A requested gain is probably not on the sketch's cycle ladder (P: 150-650, D: 300/450/500/600/750/900/1100/1300/1600)")
            st.tune = None
            skipped.append((kind, mode, t, size, rep))
            continue
        brd.recent.clear()
        hl = wait_quiet_clear(brd, args.axis, 6.0, max_err=args.health)
        _off, _jit, _ab, _n = spread(brd, args.axis, 48)
        why = None
        if hl is None:
            why = '%s never stopped moving before the step: e drifted or slewed for 6 s with no bias injected' % args.axis
        elif _jit is not None and _jit > args.health:
            why = '%s detection noise %.1f px/frame > %.1f with no bias injected (dark scene / aim)' % (args.axis, _jit, args.health)
        if why:
            unhealthy += 1
            brd.note('BENCH CHECK FAILED (%d/3): %s' % (unhealthy, why))
            if unhealthy >= 3:
                brd.close()
                sys.exit('bench check failed three times: the target is not being held (lighting, aim, focus). Everything after the last good check is suspect -- fix the bench and re-run, do not analyse this log.')
        else:
            unhealthy = 0
        if kind == 'step':
            brd.send('r')
            brd.pump(0.2)
            if st.step != size:
                if set_step_size(brd, size):
                    st.step = size
                else:
                    print('  ! could not select step %d px' % size)
                    continue
            pre = wait_quiet_clear(brd, args.axis, 6.0, max_err=4.0)
            if pre is None:
                print('  ! loop is still moving before the step (%s |e| > 4 px)' % args.axis)
            lmed, ljit, lab, ln = spread(brd, args.axis, 32)
            brd.buf = ''
            brd.send('+')
            m = brd.wait_for('# step: (tilt|pan) e_ctrl -> (-?\\d+) px', 3.0)
            if m is None or abs(int(m.group(2))) != size or m.group(1) != args.axis:
                print('  ! step not armed (echo: %s)' % (m.group(0) if m else 'none'))
                brd.send('0')
                brd.pump(0.4)
                continue
            brd.pump(settle)
            brd.send('p')
            if brd.wait_for('# loopHz=', 3.0) is None:
                print('  ! summary not received')
            if lmed is not None:
                brd.note('light %s step=%d offset=%+.1f noise_p90=%.1f abs_p90=%.1f n=%d' % (args.axis, size, lmed, ljit, lab, ln))
            brd.send('0')
            brd.pump(args.gap)
            done += 1
            print('  %-34s %s step %3d px  rep %d/%d' % (tag, args.axis, size, rep + 1, args.repeats))
        else:
            if st.rate != size:
                if set_ramp_rate(brd, size):
                    st.rate = size
                else:
                    print("  ! ramp rate %.0f px/s not reachable with 'T'" % size)
            brd.send('r')
            brd.pump(0.2)
            if wait_quiet_clear(brd, args.axis, 6.0, max_err=4.0) is None:
                print('  ! loop is still moving before the ramp')
            lmed, ljit, lab, ln = spread(brd, args.axis, 32)
            brd.buf = ''
            brd.send('R')
            m = brd.wait_for('# RAMP start axis=(\\w+) rate=([0-9.]+)', 3.0)
            if m is None:
                print('  ! ramp did not start')
                brd.send('0')
                brd.pump(0.4)
                continue
            if m.group(1) != args.axis:
                print('  ! ramp started on %s, not %s' % (m.group(1), args.axis))
            timeout = 2.0 * 85.0 / size + 4.0
            if brd.wait_for('# RAMP end', timeout) is None:
                print('  ! ramp did not finish within %.1f s' % timeout)
                brd.send('0')
                brd.pump(1.0)
                continue
            brd.send('p')
            if brd.wait_for('# loopHz=', 3.0) is None:
                print('  ! summary not received')
            if lmed is not None:
                brd.note('light %s ramp=%.0f offset=%+.1f noise_p90=%.1f abs_p90=%.1f n=%d' % (args.axis, size, lmed, ljit, lab, ln))
            brd.send('0')
            brd.pump(1.0 + args.gap)
            done += 1
            print('  %-34s %s ramp %.0f px/s  rep %d/%d' % (tag, args.axis, size, rep + 1, args.ramp_reps))
    brd.close()
    print('\n%d runs written to %s' % (done, args.logfile))
    if skipped:
        print('%d job(s) SKIPPED because their settings could not be set:' % len(skipped))
        for kind, mode, t, size, rep in skipped[:8]:
            print('   %s mode %d %s=%g rep %d' % (kind, mode, 'px' if kind == 'step' else 'px/s', size, rep + 1))
        print("   the requested value is not on the sketch's cycle ladder; this log is INCOMPLETE, do not report it as a full grid")
    print('analyse with:  python3 bench_analyze2.py %s' % args.logfile)
    return 0
if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
