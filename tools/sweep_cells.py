import argparse
import os
import subprocess
import sys
import time
HERE = os.path.dirname(os.path.abspath(__file__))
DRIVER = os.path.join(HERE, 'run_protocol2.py')

def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('--modes', default='3')
    ap.add_argument('--steps', default='20,40,60')
    ap.add_argument('--repeats', type=int, default=3)
    ap.add_argument('--window', default='1.5')
    ap.add_argument('--axis', default='tilt')
    ap.add_argument('--out', required=True, help='directory for the cell logs')
    ap.add_argument('--tries', type=int, default=8)
    ap.add_argument('--pause', type=float, default=8.0)
    ap.add_argument('--spec', action='append', required=True, help='comma-separated gain settings, e.g. k1=0.391,dg=0.900')
    ap.add_argument('--extra', default='', help='other driver flags')
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    failed = []
    for spec in args.spec:
        name = spec.replace(',', '_').replace('=', '')
        path = os.path.join(args.out, name + '.log')
        for attempt in range(1, args.tries + 1):
            if os.path.exists(path):
                os.remove(path)
            cmd = [sys.executable, DRIVER, path, '--modes', args.modes, '--steps', args.steps, '--repeats', str(args.repeats), '--window', str(args.window), '--axis', args.axis, '--preflight', '4']
            for kv in spec.split(','):
                k, v = kv.split('=')
                cmd += ['--' + k.replace('_', '-'), v]
            if args.extra:
                cmd += args.extra.split()
            out = subprocess.run(cmd, capture_output=True, text=True)
            log = os.path.join('/tmp/opencode', 'cell_%s_%d.out' % (name, attempt))
            with open(log, 'w') as f:
                f.write(out.stdout + out.stderr)
            if 'runs written' in out.stdout:
                print('  ok    %-28s attempt %d' % (spec, attempt))
                break
            why = ''
            for line in (out.stdout + out.stderr).splitlines():
                if 'pre-flight FAILED' in line or 'BENCH CHECK' in line or 'not tracking' in line:
                    why = line.strip()
                    break
            print('  retry %-28s attempt %d  %s' % (spec, attempt, why))
            time.sleep(args.pause)
        else:
            print('  GAVE UP %s' % spec)
            failed.append(spec)
    print('%d/%d cells collected%s' % (len(args.spec) - len(failed), len(args.spec), '' if not failed else '; failed: ' + ', '.join(failed)))
    return 1 if failed else 0
if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
