#!/bin/bash

set -u
cd "$(dirname "$0")/.." || exit 1
sleep 3

echo "=== extended FLC ladder ==="
python3 run_protocol3.py ../logs/s7_tilt_flc_ladder2.log \
  --modes 4 --k1 0.300,0.391,0.488 --dg 0.900,1.100 --ki 0 --dmax 8 \
  --steps 40,60 --repeats 3 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== extended PID ladder ==="
python3 run_protocol3.py ../logs/s7_tilt_pid_ladder2.log \
  --modes 1 --p 300 --d 1300,1600 \
  --steps 40,60 --repeats 3 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== chain four done ==="
