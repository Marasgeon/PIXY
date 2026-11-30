# PIXY

Firmware, bench logs and analysis scripts for the paper

> **Output Quantisation and Integral Action, Not the Control Law, Explain the
> Apparent Separation between PID and Sugeno Control on a Pixy 2 Pan-Tilt Tracker**
>
> G. S. Maraslidis, F. N. Koumboulis, M. G. Tsipouras, G. F. Fragulis
> *Applied Sciences* (MDPI)

This repository is the complete audit trail of the paper. Every number in the
manuscript is regenerated from the raw logs in `logs/` by the scripts in
`tools/`, with no manual transcription.

---

## What the paper found

On one fixed plant, with both controllers tuned by the same pre-registered
rule and every comparison repeated in both controller orders:

- A tuned PID and a tuned Sugeno controller are **not separated** by the step
  integral of absolute error at 20, 40 or 60 px in either order.
- The Sugeno controller **settles faster** at 40 and 60 px and overshoots less
  there, and that advantage **survives when the PID is given the same
  proportional coefficient**, so it is a property of the rate channel rather
  than of proportional authority.
- The largest single effect on the full-window metric is the **output
  quantisation** of the servo command. Removing it with a fractional carry
  removes the 3.4 px dead band and the resting error that comes with it, which
  is worth 44 percent of the full-window step error at 20 px in both orders but
  only 4 to 10 percent of the transient step error, so it changes where the
  loop rests rather than how it rejects the step.
- The velocity advantage reported for the Sugeno controller in earlier work is
  **integral action**, and the PID reproduces it with the same integral gain.
- The Sugeno controller shipped with the Pixy 2 library is **not viable** on
  this plant: it produces no output below 14 px, cannot hold a 20 px step and
  overshoots by about 30 px when it does move at 60 px.
- The advantage claimed by an earlier version of the work is **withdrawn** as a
  claim about the control law. It is reproduced inside one session when the
  published pair of gains is used, so the earlier measurement was sound, but it
  reverses when both controllers are tuned by the rule.

---

## The bench

| Item | Value |
|---|---|
| Board | Arduino Uno |
| Camera | Pixy 2, 316 x 208, over SPI |
| Loop rate | 61.5 to 61.8 frames per second, self-paced by the blocking camera call |
| Target | signature 3, the yellow object, 110 to 140 px wide, fixed in one position |
| Actuators | two hobby servos on the Pixy 2 pan-tilt bracket |
| Command scale | 0 to 1000, centre 500, safe pan 200 to 800, safe tilt 250 to 750 |
| Step injection | software bias added to the error the controller sees |
| Logs | plain CSV, one row per camera frame |

There is no servo position feedback, so a repeatable step cannot be produced by
moving the camera. The step is injected into the error the controller sees,
`e_ctrl = e_measured + bias`. The logged rate of change of the error is
computed from the measured error before the bias is added, so a bias change
cannot manufacture a phantom velocity in the recorded data. To the controller a
bias step is identical to a step in the reference, which is the standard
step-response test for a servomechanism.

A constant-rate bias ramp emulates a moving target. The servo has to follow a
reference that moves at a constant px/s, and the steady-state control error
during the ramp is the velocity lag. The ramp is a triangle, so the bench
returns to its starting state without a bias jump.

---

## Repository layout

```
firmware/            the sketch that produced every log in this repository
  PIDvsFUZZY_v6.ino    the bench sketch, six controller modes
  FuzzyController.h    the Sugeno controller shipped with the Pixy 2 library
  FuzzyControllerV2.h  the second design
  FuzzyControllerV3.h  the third design, used in the paper
  TrackingHarness.h    the protocol runner and the metric definitions
tools/               the analysis and figure scripts, all host side
  protocol_runs/       the shell drivers that ran each bench session
logs/                the raw bench logs, one row per camera frame
SESSION7_8_9_REPORT.md   the measured record, the source of every table
```

### The six controller modes

| Mode | Controller |
|---|---|
| 1 | PID, re-implemented as `TunablePid` so the gains can be changed at run time, and checked bit-for-bit against the library `PIDLoop` at every boot |
| 2 | the Sugeno controller shipped with the Pixy 2 library |
| 3 | the second design, uniform-`k1` Sugeno |
| 4 | the third design, with a fractional command accumulator, a gated integral and an optional rate filter |
| 5 | the PID with a gated integral |
| 6 | the PID with a fractional command carry |

The configurations measured in the paper are the PID, the PID with the
integral, the PID with the carry, the shipped controller, and the third design
at two integral settings. Mode 3 is defined for continuity with the earlier
work but is not measured here, so the effect of the carry on the fuzzy side is
not quantified.

### The gains the paper uses

| Controller | Tilt | Pan |
|---|---|---|
| PID | `P=300`, `D=1600` | `P=240`, `D=1280` |
| PID with integral | as above, `I=64` | as above |
| PID with carry | as above | as above |
| Sugeno, third design | `K1=0.391`, `D=1.100`, `dMax=8`, `Ki=0` or `0.004` | `K1=0.313`, `D=0.880` |

The pan gains are the tilt gains times the fixed ratio of 0.8 that the stock
sketch uses, for every controller. The PID integral gain of 64 equals the
fuzzy integral gain of 0.004 on the 16384 scale, so the two are matched.

---

## The metrics

| Metric | Definition |
|---|---|
| step IAE | integral of the absolute control error over the 3.0 s observation window, in pixel seconds |
| transient IAE | the same integral restricted to the first 300 ms of the step |
| offset-corrected IAE | the cell's median step IAE minus the cell's median resting error over the 2.7 s that follow the transient |
| overshoot | largest excursion past the setpoint after the first crossing, in pixels |
| settling | elapsed time to the last sustained entry into a fixed 5 px band, that is, the point after which the error never leaves the band again |
| resting error | mean absolute error over the last 15 frames of the window, in pixels |
| velocity lag | median of the control error over the up leg of a ramp, after the onset skip |
| coefficient of variation | within-cell standard deviation over within-cell mean, computed per cell without pooling the two sessions |

A first-entry settling definition would credit a controller that passes through
the band once and then oscillates, which is exactly the behaviour the fixed
band is meant to expose. The band is fixed rather than proportional to the step
so that the numbers are comparable across step sizes.

Runs that lost the target and re-acquired it are excluded from the medians,
because a re-acquisition measures the detector rather than the controller. The
number of such runs is reported in every table.

---

## The protocol

- The target is fixed in one position, so every run in sessions 7 to 9 sees
  the same plant.
- Both controllers are tuned by the same rule, fixed before the comparison
  runs: minimise the sum of the median step IAE over the 40 and 60 px steps,
  subject to a median overshoot no larger than 20 percent of the step at both.
  The ladders use three repetitions per cell, the comparison uses five.
- Every comparison that matters is made twice, once with all runs of one
  controller first and all runs of the other second, so that bench drift cannot
  masquerade as a controller difference. Each invocation of the protocol
  runner opens the serial port, which resets the board, so one session is one
  invocation and the arms of that session run in a fixed order. The two orders
  are two sessions, not an interleaving of individual runs.
- The spread of the same cell between the two sessions is the measured noise
  floor of the bench: 12 percent at the worst cell of the arms that matter and
  26 percent for the Sugeno controller.
- A difference is called a result only if it exceeds 30 percent in both orders
  and the exact two-sided Mann-Whitney test rejects in both. Simulating that
  rule at the measured dispersion gives a detectable difference of about
  40 percent, not 30 percent.

---

## Reproducing the tables

The scripts find their siblings and the log directory relative to their own
location, so they can be run from anywhere inside a clone. Set `PIXY_LOGS` to
point the analysis at a different log directory.

```
cd tools

python3 analyse_step_matrix.py ../logs/s8_steps_A.log
python3 analyse_step_matrix.py ../logs/s8_steps_B.log
python3 analyse_v3.py
python3 power_statement.py
python3 ladder_selection_rule.py
python3 ladder_table_rows.py
python3 compute_cost.py
python3 flc_shape_factor.py
python3 shipped_flc_characteristics.py
python3 bench_quality.py ../logs/*.log
```

| Script | What it produces |
|---|---|
| `analyse_step_matrix.py` | the step IAE, transient IAE, overshoot, settling and resting error of every cell of a log, with the exact Mann-Whitney test |
| `analyse_v3.py` | the offset-corrected step IAE, the power of the decision rule as applied, the ladder sensitivity and the matched-proportional-authority comparison |
| `power_statement.py` | the power of the exact test and the bootstrap intervals for the median difference |
| `ladder_selection_rule.py`, `ladder_table_rows.py` | the tuning ladders and the rule that selects the gains |
| `compute_cost.py` | the measured controller update time out of the logs |
| `flc_shape_factor.py` | the shape factor `S(e, de)` of the third design, evaluated in closed form from the implementation |
| `shipped_flc_characteristics.py` | the dead-band audit of the shipped controller, rule by rule |
| `bench_analyze3.py` | the log parser and the metric definitions used by all of the above |
| `bench_quality.py` | the classification of a log by the quality of its own instrumented rows |
| `make_figs_v2.py`, `make_s_map.py`, `make_surface_v2.py` | the figures, written to a `figures` directory next to the scripts |

Only the Python standard library is needed for the analysis. The figure
scripts need `numpy` and `matplotlib`.

## Reproducing the bench sessions

The shell drivers in `tools/protocol_runs/` are the exact commands that ran
each session. They expect the Arduino on `/dev/ttyACM0` and the sketch
uploaded from `firmware/`.

```
cd tools/protocol_runs
bash s8_final_matrix_ramps_pan.sh
```

Each driver runs `run_protocol3.py`, which opens the serial port, drives the
sketch over its serial command set, and writes the log. Because opening the
serial port resets the board, every invocation is one session.

## Building the firmware

```
arduino-cli compile --fqbn arduino:avr:uno firmware/PIDvsFUZZY_v6.ino
```

The build occupies 31,790 of 32,256 bytes of flash (98 percent) and 1,562 of
2,048 bytes of global memory (76 percent), leaving 486 bytes for locals and
the stack. At start-up the sketch checks its `TunablePid` against the library
`PIDLoop` on 30 samples and runs a direction self-test; both must pass before
any run is accepted.

---

## A note on the comments

The code in this repository has been stripped of comments and docstrings. The
behaviour is unchanged, and that was verified rather than assumed:

- The five firmware files compile to a **byte-identical** `.hex` image, with
  the same flash and RAM figures quoted in the paper.
- The seventeen Python files are identical to their originals at the level of
  the abstract syntax tree, with the module docstring retained only where the
  program prints it.
- The eleven analysis scripts that run without hardware produce output
  byte-identical to the originals.
- The four figures render identically to the originals.

The one exception is the licence notice at the top of
`firmware/FuzzyController.h`, which was put back after the comments were
stripped because the licence it comes from requires the notice to be kept
intact. It is a legal notice, not commentary, and it does not affect the
compiled image.

The explanation of the method that the comments carried is in this README and
in `SESSION7_8_9_REPORT.md`.

## Log format

Each log begins with a header block of the boot diagnostics and then one CSV
row per camera frame.

```
t_ms,mode,n,pan_e,pan_ectl,pan_de,tilt_e,tilt_ectl,tilt_de,pan_cmd,tilt_cmd,pan_du,tilt_du,lost,bias,axis
```

| Column | Meaning |
|---|---|
| `t_ms` | milliseconds since the sketch started |
| `mode` | the controller mode in force, 1 to 6 |
| `n` | number of frames since the last log line |
| `pan_e`, `tilt_e` | the measured control error, in pixels |
| `pan_ectl`, `tilt_ectl` | the control error with the injected bias added |
| `pan_de`, `tilt_de` | the rate of change of the measured error, in pixels per frame |
| `pan_cmd`, `tilt_cmd` | the command sent to the servo, 0 to 1000 |
| `pan_du`, `tilt_du` | the change in that command |
| `lost` | cumulative frames without a target block since the last reset |
| `bias` | the injected bias, in pixels |
| `axis` | the axis the bias was injected into |

## Licence

The work in this repository that is the authors' own, that is the sketch
`PIDvsFUZZY_v6.ino`, the controller designs `FuzzyControllerV2.h` and
`FuzzyControllerV3.h`, the harness `TrackingHarness.h`, the analysis and
figure scripts, the session drivers and the documentation, is licensed under
the **GNU General Public License version 3**. The full text is in `LICENSE`.

One file is not the authors' own. `firmware/FuzzyController.h` is a copy of a
file from the Pixy2 Arduino library, distributed by Charmed Labs under the
**GNU General Public License version 2**, and it is included here so that the
audit of the shipped controller can be checked against the source rather than
taken on trust. It is not relicensed. Its licence notice is kept intact at the
top of the file, as that licence requires, which is the one comment in this
repository that was deliberately put back after the comments were stripped. See
`NOTICE` for the full position.
