#!/bin/bash

set -u
cd "$(dirname "$0")/.." || exit 1

while kill -0 233568 2>/dev/null; do sleep 5; done
sleep 2

echo "=== B: reversed order ==="
python3 run_protocol3.py ../logs/s7_steps_B.log \
  --modes 6,5,4,2,1 --p 400 --d 1600 --pi 64 \
  --k1 0.391 --dg 0.700 --ki 0.004,0 --dmax 8 \
  --steps 20,40,60,70 --repeats 5 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== ramps ==="
python3 run_protocol3.py ../logs/s7_ramps.log --no-steps \
  --ramp 20,40,60 --ramp-modes 1,2,4,5,6 --ramp-reps 3 \
  --p 400 --d 1600 --pi 64 --k1 0.391 --dg 0.700 \
  --ki 0,0.004 --dmax 8 --preflight 3 --health 2.0

echo "=== pan gain ladder ==="
python3 run_protocol3.py ../logs/s7_pan_ladder.log --axis pan \
  --modes 1 --p 300,400,500 --d 1100,1600 \
  --steps 40,60 --repeats 3 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== chain done ==="
