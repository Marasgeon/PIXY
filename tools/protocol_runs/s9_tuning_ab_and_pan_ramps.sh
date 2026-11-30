#!/bin/bash

set -u
cd "$(dirname "$0")/.." || exit 1
sleep 2

echo "=== run A, PID first ==="
python3 run_protocol3.py ../logs/s9_tuning_ab_A.log \
  --modes 1,4 --p 300,400 --d 1600 \
  --k1 0.391 --dg 0.700,1.100 --ki 0 --dmax 8 \
  --steps 20,40,60 --repeats 5 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== run A, reversed order ==="
python3 run_protocol3.py ../logs/s9_tuning_ab_B.log \
  --modes 4,1 --p 300,400 --d 1600 \
  --k1 0.391 --dg 0.700,1.100 --ki 0 --dmax 8 \
  --steps 20,40,60 --repeats 5 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== run B, pan ramps ==="
python3 run_protocol3.py ../logs/s9_pan_ramps.log --axis pan --no-steps \
  --ramp 20,40,60 --ramp-modes 1,2,4,5,6 --ramp-reps 3 \
  --p 300 --d 1600 --pi 64 --k1 0.391 --dg 1.100 \
  --ki 0,0.004 --dmax 8 --preflight 3 --health 2.0

echo "=== session nine done ==="
