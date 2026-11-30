#!/bin/bash

set -u
cd "$(dirname "$0")/.." || exit 1
PP=300
PD=1600
K1=0.391
FD=1.100
sleep 2

echo "=== final matrix, PID first ==="
python3 run_protocol3.py ../logs/s8_steps_A.log \
  --modes 1,2,4,5,6 --p "$PP" --d "$PD" --pi 64 \
  --k1 "$K1" --dg "$FD" --ki 0,0.004 --dmax 8 \
  --steps 20,40,60 --repeats 5 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== final matrix, reversed order ==="
python3 run_protocol3.py ../logs/s8_steps_B.log \
  --modes 6,5,4,2,1 --p "$PP" --d "$PD" --pi 64 \
  --k1 "$K1" --dg "$FD" --ki 0.004,0 --dmax 8 \
  --steps 20,40,60 --repeats 5 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== ramps ==="
python3 run_protocol3.py ../logs/s8_ramps.log --no-steps \
  --ramp 20,40,60 --ramp-modes 1,2,4,5,6 --ramp-reps 3 \
  --p "$PP" --d "$PD" --pi 64 --k1 "$K1" --dg "$FD" \
  --ki 0,0.004 --dmax 8 --preflight 3 --health 2.0

echo "=== pan head to head, PID first ==="
python3 run_protocol3.py ../logs/s8_pan_A.log --axis pan \
  --modes 1,2,4 --p "$PP" --d "$PD" --pi 64 \
  --k1 "$K1" --dg "$FD" --ki 0,0.004 --dmax 8 \
  --steps 40,60 --repeats 5 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== pan head to head, reversed order ==="
python3 run_protocol3.py ../logs/s8_pan_B.log --axis pan \
  --modes 4,2,1 --p "$PP" --d "$PD" --pi 64 \
  --k1 "$K1" --dg "$FD" --ki 0.004,0 --dmax 8 \
  --steps 40,60 --repeats 5 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== chain five done ==="
