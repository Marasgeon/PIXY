#!/bin/bash

set -u
cd "$(dirname "$0")/.." || exit 1

while kill -0 234374 2>/dev/null; do sleep 5; done
sleep 2

echo "=== tilt PID ladder ==="
python3 run_protocol3.py ../logs/s7_tilt_pid_ladder.log \
  --modes 1 --p 350,400,450 --d 1300,1600 \
  --steps 40,60 --repeats 3 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== tilt FLC ladder ==="
python3 run_protocol3.py ../logs/s7_tilt_flc_ladder.log \
  --modes 4 --k1 0.391,0.488 --dg 0.700,0.900 --ki 0 --dmax 8 \
  --steps 40,60 --repeats 3 --window 3.0 --settle 3.5 \
  --gap 0.6 --preflight 3 --health 2.0

echo "=== chain two done ==="
