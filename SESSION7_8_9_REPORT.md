# Bench record, sessions 7, 8 and 9

Every measurement behind the v2 revision of the paper, with the exact command
that produced it and the tool that reads it back. Nothing in this file is
transcribed by hand from a screen: the tables are the output of the scripts
named beside them, and the scripts are beside the logs they read.

The logs live in `~/Arduino/PIDvsFUZZY/ino/logs/`.
The scripts live in `~/Arduino/PIDvsFUZZY/ino/tools/`.
The protocol scripts are in `~/Arduino/PIDvsFUZZY/ino/tools/protocol_runs/`.

---

## 1. What changed between the published version and this one

The published version of the paper compared a re-tuned PID against a Sugeno
controller whose rate gain had been carried forward from an earlier tuning
session rather than selected by the rule it stated. The reviewer asked for the
comparison to be made between two properly tuned controllers and for the PID
to be given the integral term and the fractional command carry that the fuzzy
controller already had. Both were done. The result changed the paper's
conclusion, and the record below is what supports the new one.

Three further changes to the bench itself:

- The yellow object is fixed in the bench and no longer moves, so every run
  shares one geometry and one plant.
- The firmware gained two controller modes, a PID with integral action (mode 5)
  and a PID with a fractional command carry (mode 6), both built on the same
  `TunablePid` object so that no new RAM-resident class was needed.
- The protocol runner gained the two new modes and the `--pi` ladder.

The outcome of the three sessions is that the published conclusion does not
survive. Measured inside one session, with both controllers tuned by the same
rule on the same plant, a Sugeno controller and a PID are not separated by the
step integral of absolute error at any step size, and the sign of the effect
at the two smaller steps is the opposite of the one the published version
reported. Section 8 gives the measurement.

## 2. State of the rig

| item | value |
|---|---|
| controller | Arduino Uno, ATmega328P at 16 MHz |
| camera | Pixy 2 on SPI, 316 by 208 pixels, 61.5 to 61.8 frames per second |
| axes | two RCS servos, command 0 to 1000, safe window 200 to 800 on pan and 250 to 750 on tilt |
| target | yellow marker, taught as signature 3, fixed at the bench position |
| target size | 110 to 140 px wide, 55 to 71 px high |
| step window | 3.0 s, sample rate the camera rate |
| repetitions | 5 per cell in the comparison sessions, 3 per cell in the tuning ladders, 3 legs per ramp cell |
| pre-flight gate | 90th percentile of the frame-to-frame error change over adjacent quiet frame pairs below 2 px per frame, exactly one detected block, no lost frames |

## 3. Firmware

The sketch is `~/Arduino/PIDvsFUZZY/ino/PIDvsFUZZY_v6/PIDvsFUZZY_v6.ino`.
It is a copy of the v5 sketch, so v5 remains available for comparison, and it
adds the two PID modes, the `tunePidI` ladder and the `I` key.

Build and upload, as executed:

```
arduino --verify --board arduino:avr:uno PIDvsFUZZY_v6/PIDvsFUZZY_v6.ino
arduino --upload  --board arduino:avr:uno --port /dev/ttyACM0 \
        PIDvsFUZZY_v6/PIDvsFUZZY_v6.ino
```

| resource | used | of | percent |
|---|---|---|---|
| flash | 31,790 bytes | 32,256 bytes | 98 |
| globals | 1,562 bytes | 2,048 bytes | 76 |
| space the compiler leaves for locals and stack | 486 bytes | | |
| free at run time, reported by the sketch | 180 bytes at start-up, 164 bytes in the periodic report | | |

Two checks run at every start-up and are logged in the banner of every session:

```
# pidchk: 30 samples, 0 mismatches: identical to PIDLoop
# selftest e=+50 -> dcmd: PID=+19 FLC v1=+14 FLC v2=+19 FLC v3=+20
# selftest PASS
```

Modes 5 and 6 reuse the PID object with the integral term and the fractional
carry enabled, so their sign follows the PID and needs no separate test.

## 4. Log inventory

Every log is a plain text file with one CSV row per camera frame, plus the
banner, the gain echoes and the per-run summary blocks. The `.keys` file
beside each log records every key the host sent with its timestamp.

| log | what it holds | command |
|---|---|---|
| `s7_steps_A.log` | step matrix, PID first, fuzzy controller at the carried forward rate gain | `run_protocol3.py ../logs/s7_steps_A.log --modes 1,2,4,5,6 --p 400 --d 1600 --pi 64 --k1 0.391 --dg 0.700 --ki 0,0.004 --dmax 8 --steps 20,40,60,70 --repeats 5 --window 3.0 --settle 3.5 --gap 0.6 --preflight 3 --health 2.0` |
| `s7_steps_B.log` | the same matrix in the reversed order | as above with `--modes 6,5,4,2,1 --ki 0.004,0` |
| `s7_ramps.log` | tilt ramps, six arms | `run_protocol3.py ../logs/s7_ramps.log --no-steps --ramp 20,40,60 --ramp-modes 1,2,4,5,6 --ramp-reps 3 ...` |
| `s7_pan_ladder.log` | pan-axis PID ladder, 6 cells, 3 repetitions | `run_protocol3.py ../logs/s7_pan_ladder.log --axis pan --modes 1 --p 300,400,500 --d 1100,1600 --steps 40,60 --repeats 3` |
| `s7_tilt_pid_ladder.log` | tilt PID ladder, 6 cells | `run_protocol3.py ../logs/s7_tilt_pid_ladder.log --modes 1 --p 350,400,450 --d 1300,1600 --steps 40,60 --repeats 3` |
| `s7_tilt_flc_ladder.log` | tilt Sugeno ladder, 4 cells | `run_protocol3.py ../logs/s7_tilt_flc_ladder.log --modes 4 --k1 0.391,0.488 --dg 0.700,0.900 --ki 0 --dmax 8 --steps 40,60 --repeats 3` |
| `s7_tilt_pid_ladder2.log` | tilt PID ladder, the two lower proportional cells | `--modes 1 --p 300 --d 1300,1600 --steps 40,60 --repeats 3` |
| `s7_tilt_flc_ladder2.log` | tilt Sugeno ladder, the remaining six cells | `--modes 4 --k1 0.300,0.391,0.488 --dg 0.900,1.100 --ki 0 --dmax 8 --steps 40,60 --repeats 3` |
| `s8_steps_A.log` | the final step matrix at the rule-selected gains, PID first | `run_protocol3.py ../logs/s8_steps_A.log --modes 1,2,4,5,6 --p 300 --d 1600 --pi 64 --k1 0.391 --dg 1.100 --ki 0,0.004 --dmax 8 --steps 20,40,60 --repeats 5 --window 3.0 --settle 3.5 --gap 0.6 --preflight 3 --health 2.0` |
| `s8_steps_B.log` | the same in the reversed order | as above with `--modes 6,5,4,2,1 --ki 0.004,0` |
| `s8_ramps.log` | tilt ramps at the final gains | `run_protocol3.py ../logs/s8_ramps.log --no-steps --ramp 20,40,60 --ramp-modes 1,2,4,5,6 --ramp-reps 3 ...` |
| `s8_pan_A.log` | pan-axis head to head, PID first | `run_protocol3.py ../logs/s8_pan_A.log --axis pan --modes 1,2,4 --p 300 --d 1600 --k1 0.391 --dg 1.100 --ki 0,0.004 --dmax 8 --steps 40,60 --repeats 5` |
| `s8_pan_B.log` | the same in the reversed order | as above with `--modes 4,2,1 --ki 0.004,0` |
| `s9_tuning_ab_A.log` | the tuning artefact, measured within one session, PID first | `run_protocol3.py ../logs/s9_tuning_ab_A.log --modes 1,4 --p 300,400 --d 1600 --k1 0.391 --dg 0.700,1.100 --ki 0 --dmax 8 --steps 20,40,60 --repeats 5` |
| `s9_tuning_ab_B.log` | the same in the reversed order | as above with `--modes 4,1` |
| `s9_pan_ramps.log` | pan-axis ramps, six arms | `run_protocol3.py ../logs/s9_pan_ramps.log --axis pan --no-steps --ramp 20,40,60 --ramp-modes 1,2,4,5,6 --ramp-reps 3 ...` |

Notes on the protocol as run:

- The step ladder of the firmware offers 20, 40, 60 and 80 px. The 70 px step
  that the reviewer suggested could not be selected, and the runner reported
  `! could not select step 70 px` five times per arm in sessions 7. The step set
  of the paper is therefore 20, 40 and 60 px. The 80 px step of the published
  version is out of the scene at the fixed position, where the object occupies
  110 to 140 px of the 316 px frame width.
- Each invocation of the runner opens the serial port, which resets the
  controller, so every log above is a separate session. The two orders of a
  comparison are therefore two sessions, and the spread of the same cell
  between them is the noise floor.
- The `--ki` list applies to the Sugeno controller only, so `--ki 0,0.004`
  produces two cells of that controller and leaves the others alone.

## 5. The tuning ladders and the rule that selected the gains

The rule was fixed before the comparison runs and is the same for both
controllers: minimise the sum of the median step IAE over the 40 and 60 px
steps, subject to a median overshoot no larger than 20 percent of the step at
both steps. Each cell was measured with three repetitions in one session.

Reader: `tools/ladder_selection_rule.py`, table rows from
`tools/ladder_table_rows.py`.

### PID ladder

| cell | 40 px IAE (px s) | 60 px IAE (px s) | overshoot at 40 px | overshoot at 60 px | sum | rule |
|---|---|---|---|---|---|---|
| $P=300$, $D=1300$ | 8.0 [8.0 to 8.4] | 13.8 | 8.0 | 9.0 | 21.8 | yes |
| $P=300$, $D=1600$ | 8.7 [8.6 to 9.3] | 9.9 | 8.0 | 8.0 | 18.6 | yes |
| $P=350$, $D=1300$ | 10.2 [9.6 to 10.4] | 11.0 | 8.0 | 10.0 | 21.2 | yes |
| $P=350$, $D=1600$ | 9.5 [8.6 to 10.1] | 11.7 | 7.0 | 14.0 | 21.2 | no |
| $P=400$, $D=1300$ | 8.1 [8.1 to 9.2] | 14.1 | 12.0 | 28.0 | 22.2 | no |
| $P=400$, $D=1600$ | 7.8 [7.6 to 8.2] | 13.5 | 12.0 | 37.0 | 21.3 | no |
| $P=450$, $D=1300$ | 9.9 [9.0 to 10.4] | 16.5 | 18.0 | 35.0 | 26.4 | no |
| $P=450$, $D=1600$ | 6.6 [6.4 to 7.9] | 13.1 | 14.0 | 32.0 | 19.8 | no |

Selected: **$P=300$, $D=1600$**, sum 18.6 px s.

### Sugeno ladder

| cell | 40 px IAE (px s) | 60 px IAE (px s) | overshoot at 40 px | overshoot at 60 px | sum | rule |
|---|---|---|---|---|---|---|
| $K_1=0.300$, $D=0.900$ | 8.5 [8.0 to 10.3] | 15.8 | 5.0 | 6.0 | 24.3 | yes |
| $K_1=0.300$, $D=1.100$ | 9.4 [9.1 to 9.5] | 16.1 | 5.0 | 4.0 | 25.5 | yes |
| $K_1=0.391$, $D=0.700$ | 11.1 [11.0 to 11.3] | 17.7 | 8.0 | 14.0 | 28.8 | no |
| $K_1=0.391$, $D=0.900$ | 9.7 [9.2 to 10.2] | 16.7 | 6.5 | 7.5 | 26.3 | yes |
| $K_1=0.391$, $D=1.100$ | 9.9 [9.8 to 10.2] | 10.3 | 6.0 | 6.0 | 20.2 | yes |
| $K_1=0.488$, $D=0.700$ | 14.3 [12.9 to 14.3] | 22.9 | 19.0 | 29.0 | 37.3 | no |
| $K_1=0.488$, $D=0.900$ | 11.7 [9.1 to 12.6] | 21.3 | 14.0 | 22.0 | 33.0 | no |
| $K_1=0.488$, $D=1.100$ | 9.8 [9.7 to 11.2] | 19.5 | 14.0 | 15.0 | 29.3 | no |

Selected: **$K_1=0.391$, $D=1.100$**, sum 20.2 px s.

Three facts follow, and they are the reason the published conclusion does not
survive.

1. The cell the published version carried for the Sugeno controller,
   $D=0.700$, is the worst of the three cells at $K_1=0.391$ and is rejected by
   the rule. It sums to 28.8 px s, 42 percent worse than the selected cell.
2. The cell the published version carried for the PID, $P=400$ with
   $D=1600$, is also rejected by the rule, on overshoot. Its sum, 21.3, is
   15 percent worse than the selected cell. Its overshoot is 12 px at 40 px
   and 37 px at 60 px, against limits of 8 and 12 px.
3. The derivative gain of both selections is the largest value the firmware
   ladder offers, 1600 for the PID and 1.100 for the Sugeno controller, so
   neither controller could be given more rate authority without editing the
   build. The comparison is symmetric in that respect.

The ladder also shows how unstable the overshoot is at the largest step. The
cell $P=400$, $D=1600$ overshoots by 12 px at 40 px and 37 px at 60 px in the
ladder session, and by 10 and 8 px in the comparison sessions. The 20 percent
constraint is therefore applied to a quantity that is not repeatable, which is
why the rule uses the sum over two steps and not one cell.

## 6. The comparison sessions

Reader: `tools/analyse_step_matrix.py`. Each cell is the median of five runs
with the interquartile range in brackets, and every cell contains five runs
that converged unless stated. Step IAE in pixel seconds over the 3.0 s window.

### Session one, PID first, `s8_steps_A.log`

| arm | 20 px | 40 px | 60 px |
|---|---|---|---|
| PID, $P=300$, $D=1600$ | 7.0 [6.6, 7.1] | 8.8 [8.0, 9.1] | 11.8 [9.8, 12.5] |
| PID with integral, $I=64$ | 6.4 [5.0, 6.6] | 8.4 [7.8, 9.1] | 12.0 [11.7, 12.2] |
| PID with fractional carry | 3.9 [3.9, 4.7] | 7.7 [7.3, 8.0] | 9.0 [9.0, 9.5] |
| Sugeno v3, $K_i=0$ | 7.5 [7.5, 7.6] | 9.8 [9.3, 10.8] | 14.8 [11.2, 15.4] |
| Sugeno v3, $K_i=0.004$ | 6.6 [5.9, 8.9] | 7.5 [6.8, 8.8] | 16.4 [16.4, 17.1] |
| Sugeno v1, shipped | 12.7, 1 of 5 converged | 13.6 [13.1, 13.7] | 23.9 [19.7, 28.7] |

### Session two, PID last, `s8_steps_B.log`

| arm | 20 px | 40 px | 60 px |
|---|---|---|---|
| PID, $P=300$, $D=1600$ | 7.4 [6.5, 7.5] | 7.8 [7.3, 8.9] | 12.1 [10.2, 13.0] |
| PID with integral, $I=64$ | 5.4 [5.4, 5.6] | 7.9 [7.2, 8.0] | 9.9 [9.9, 10.7] |
| PID with fractional carry | 4.1 [4.0, 4.4] | 7.4 [6.6, 7.6] | 9.2 [7.6, 10.2] |
| Sugeno v3, $K_i=0$ | 5.6 [5.5, 5.9] | 7.8 [6.4, 10.2] | 13.0 [11.5, 14.2] |
| Sugeno v3, $K_i=0.004$ | 6.8 [6.6, 9.3] | 9.3 [8.4, 10.2] | 6.8 [6.5, 15.5] |
| Sugeno v1, shipped | 17.2, 1 of 5 converged | 14.5 [13.6, 15.8] | 24.3 [24.3, 28.7] |

### Secondary metrics, median of five runs

Overshoot in pixels, time to the last sustained entry into the fixed 5 px band
in milliseconds, and the resting error in pixels, for the session one / session
two pair.

| arm | step | overshoot | settling | resting error |
|---|---|---|---|---|
| PID | 20 | 2 / 2 | 114 / 372 | 2.1 / 1.6 |
| PID | 40 | 11 / 6 | 341 / 438 | 0.8 / 0.9 |
| PID | 60 | 10 / 8 | 358 / 422 | 2.0 / 2.5 |
| PID with integral | 20 | 5 / 5 | 114 / 130 | 1.5 / 0.9 |
| PID with integral | 40 | 11 / 13 | 390 / 195 | 0.2 / 0.7 |
| PID with integral | 60 | 15 / 13 | 325 / 325 | 3.0 / 0.8 |
| PID with fractional carry | 20 | 3 / 5 | 114 / 98 | 0.6 / 0.8 |
| PID with fractional carry | 40 | 7 / 7 | 373 / 259 | 0.7 / 0.5 |
| PID with fractional carry | 60 | 13 / 12 | 356 / 406 | 0.1 / 0.1 |
| Sugeno v3, $K_i=0$ | 20 | 5 / 5 | 163 / 148 | 1.9 / 1.1 |
| Sugeno v3, $K_i=0$ | 40 | 5 / 4 | 163 / 162 | 1.7 / 0.3 |
| Sugeno v3, $K_i=0$ | 60 | 7 / 5 | 244 / 162 | 3.0 / 1.9 |
| Sugeno v3, $K_i=0.004$ | 20 | 4 / 5 | 161 / 1265 | 1.4 / 0.9 |
| Sugeno v3, $K_i=0.004$ | 40 | 3 / 7 | 130 / 211 | 2.5 / 2.5 |
| Sugeno v3, $K_i=0.004$ | 60 | 7 / 2 | 1883 / 179 | 4.5 / 0.2 |

The Sugeno controller settles faster than the PID at 40 and 60 px in both
sessions, by a factor of 1.5 to 2.7, and overshoots less. Its full-window
integral is not better, because its resting error is larger.

## 7. Gaps against the PID, with the exact test

Gap as a percentage of the PID median of the same session and step, with the
two-sided exact Mann-Whitney probability. Negative means the arm is worse than
the PID. Full-window metric first, transient over the first 300 ms second.

| comparison | 20 px | 40 px | 60 px |
|---|---|---|---|
| **full window, session one / session two** | | | |
| Sugeno v3, $K_i=0$ | $-8$ [0.06] / $+24$ [0.03] | $-11$ [0.42] / $-0$ [0.84] | $-26$ [0.42] / $-7$ [0.55] |
| Sugeno v3, $K_i=0.004$ | $+6$ [1.00] / $+8$ [0.84] | $+15$ [0.31] / $-20$ [0.22] | $-40$ [0.008] / $+44$ [0.69] |
| PID with integral | $+8$ [0.42] / $+27$ [0.008] | $+5$ [1.00] / $-2$ [1.00] | $-2$ [0.84] / $+18$ [0.69] |
| PID with fractional carry | $+44$ [0.008] / $+45$ [0.008] | $+13$ [0.22] / $+5$ [0.31] | $+23$ [0.22] / $+24$ [0.10] |
| **transient, session one / session two** | | | |
| Sugeno v3, $K_i=0$ | $-38$ [0.008] / $-11$ [0.15] | $-1$ [1.00] / $-18$ [0.008] | $-16$ [0.008] / $-19$ [0.15] |
| Sugeno v3, $K_i=0.004$ | $-31$ [0.10] / $-13$ [0.15] | $+13$ [0.15] / $-17$ [0.15] | $-16$ [0.016] / $-17$ [0.31] |
| PID with integral | $-8$ [0.42] / $+8$ [0.22] | $+12$ [0.22] / $-5$ [0.69] | $-3$ [0.55] / $-10$ [0.69] |
| PID with fractional carry | $+4$ [0.69] / $+10$ [0.55] | $+19$ [0.06] / $-0$ [1.00] | $+1$ [1.00] / $-9$ [0.84] |
| Sugeno v1, shipped | 1 of 5 converged | $-55$ [0.008] / $-87$ [0.008] | $-103$ [0.008] / $-101$ [0.008] |

Bootstrap intervals for the median difference, PID minus the other arm, in
pixel seconds, from `tools/power_statement.py`. The intervals that exclude
zero are the ones the paper may lean on.

| comparison | 20 px | 40 px | 60 px |
|---|---|---|---|
| Sugeno v3, $K_i=0$ | $-0.5$ [$-2.2$, $0.0$] / $+1.8$ [$+0.1$, $+2.3$] | $-1.0$ [$-3.6$, $+3.4$] / $-0.0$ [$-3.0$, $+3.9$] | $-3.0$ [$-7.9$, $+5.0$] / $-0.9$ [$-5.9$, $+4.9$] |
| PID with fractional carry | $+3.1$ [$+1.6$, $+3.6$] / $+3.3$ [$+1.5$, $+3.7$] | $+1.1$ [$-0.5$, $+3.8$] / $+0.4$ [$-0.9$, $+2.8$] | $+2.7$ [$-2.2$, $+4.2$] / $+2.9$ [$-1.3$, $+5.4$] |
| Sugeno v1, shipped | not estimable | $-4.8$ [$-11.9$, $-2.2$] / $-6.8$ [$-10.9$, $-4.3$] | $-12.1$ [$-19.1$, $-7.0$] / $-12.2$ [$-18.9$, $-11.2$] |

Reading of the two tables:

- The tuned PID and the tuned Sugeno controller are not separated at any step
  size in both sessions. The gaps are between 0 and 26 percent, below the
  30 percent decision threshold of the protocol, and the two sessions disagree
  in sign at 20 px.
- The one result that survives in both sessions at every metric is the
  fractional carry: 44 percent against the plain PID at 20 px, with a
  probability of 0.008 in both sessions and a bootstrap interval that excludes
  zero. At 60 px the same arm is 23 and 24 percent better, which is below the
  threshold and is reported as not a result.
- The shipped controller is worse than the PID at 40 and 60 px by a factor of
  1.5 to 2.2, and it cannot hold a 20 px step at all.
- The integral arm of the PID does not separate from the plain PID on step
  response in either session.

## 8. The tuning artefact, measured inside one session

The published version compared a PID at $P=400$, $D=1600$ with a Sugeno
controller at $K_1=0.391$, $D=0.700$. The revision compares a PID at $P=300$,
$D=1600$ with a Sugeno controller at $K_1=0.391$, $D=1.100$. A cross-session
comparison of the two pairs is the kind of comparison the protocol forbids, so
all four tunings were measured inside one session instead, in both orders.
Logs `s9_tuning_ab_A.log` and `s9_tuning_ab_B.log`, five repetitions per cell,
step IAE in pixel seconds, session one / session two.

| tunings | 20 px | 40 px | 60 px |
|---|---|---|---|
| PID, $P=300$, $D=1600$ | 6.5 / 7.1 | 9.4 / 9.4 | 10.9 / 9.9 |
| PID, $P=400$, $D=1600$ | 6.4 / 6.3 | 9.5 / 9.0 | 11.9 / 12.3 |
| Sugeno v3, $K_1=0.391$, $D=0.700$ | 10.8 / 10.7 | 11.5 / 11.4 | 17.9 / 18.2 |
| Sugeno v3, $K_1=0.391$, $D=1.100$ | 4.9 / 4.6 | 8.0 / 6.1 | 12.9 / 14.3 |

Gap of the PID against the Sugeno controller, as a percentage of the PID median,
as order one / order two. A positive gap means the PID has the lower step IAE.

| pair | 20 px | 40 px | 60 px |
|---|---|---|---|
| published pair, $P=400$ against $D=0.700$ | $+69$ / $+70$ | $+21$ / $+27$ | $+50$ / $+48$ |
| rule-selected pair, $P=300$ against $D=1.100$ | $-25$ / $-35$ | $-15$ / $-35$ | $+18$ / $+44$ |
| published pair, 40 and 60 px summed | $+37$ / $+39$ | | |
| rule-selected pair, 40 and 60 px summed | $+3$ / $+6$ | | |

The published pair reproduces the published conclusion inside one session. Over
the two steps the earlier version could resolve, the PID is 37 and 39 percent
better, which is inside the 35 to 46 percent band that version reported, so
the earlier measurement was not a session artefact.

The rule-selected pair reverses the sign at the two smaller steps. The fuzzy
controller is 25 and 35 percent better at 20 px, 15 and 35 percent better at
40 px, and the PID is 18 and 44 percent better at 60 px. Every one of those
gaps straddles the 30 percent decision threshold between the two orders, so
none of them is a result either, and the sum over the two reproducible steps
is 3 and 6 percent in favour of the PID. The conclusion the revision can
defend is that the two controllers, each tuned by the same rule on the same
plant, are not separated by the step integral of absolute error at any step
size.

The secondary metrics point the same way. In session one the Sugeno controller
at $D=1.100$ settles in 146, 179 and 162 ms at 20, 40 and 60 px, against the
PID's 114, 308 and 405 ms. In session two the fuzzy controller settles in 131,
147 and 162 ms against the PID's 130, 356 and 357 ms. The fuzzy controller is
faster to settle at 40 and 60 px in both orders, by a factor of 1.7 to 2.2, and
it overshoots by 4 to 6 px against the PID's 6 to 16 px.

The mechanism is visible in the ladder of Section 5. At $D=0.700$ the fuzzy
controller's equivalent rate gain is 0.21 to 1.68 units per pixel per frame
against the PID's constant 1.563, so it is weaker over most of its working
plane and it loses. At $D=1.100$ the range is 0.33 to 2.63, the strong corner
becomes competitive, and the two controllers are level.

## 9. Ramps

Reader: `tools/bench_analyze3.py`, the ramp section. The lag is the median
control error over the steady part of the leg, after the first 35 percent is
discarded, over three legs per cell. `s8_ramps.log`.

| arm | 20 px/s | 40 px/s | 60 px/s |
|---|---|---|---|
| PID | 3.0 | 5.0 | 6.5 |
| PID with integral | 0.0 | 1.0 | 2.0 |
| PID with fractional carry | 2.0 | 3.0 | 5.0 |
| Sugeno v3, $K_i=0$ | 1.0 | 2.0 | 3.0 |
| Sugeno v3, $K_i=0.004$ | 0.0 | 1.0 | 2.0 |
| Sugeno v1, shipped | 13.0 | 17.0 | 20.0 |

The published version's velocity result replicates, and the control arm
explains it. The Sugeno controller tracks a constant velocity 2 to 3.5 px
better than the plain PID, and the PID with the same integral gain reaches the
same lag as the Sugeno controller with that integral, 0, 1 and 2 px.

## 10. The pan axis

The pan gains are the tilt gains times the fixed ratio 0.8 that the stock
sketch uses, for every controller, so a pan ladder searches the tilt gains
that produce the pan gains. `s7_pan_ladder.log` gave the pan ladder of the
PID, with three repetitions per cell, and two of the six cells satisfied the
overshoot constraint at both steps, $P=300$ with $D=1100$ at a sum of 21.5
px s and $P=300$ with $D=1600$ at 24.3 px s. The head to head was then run at
the gains the rule selected on the tilt axis, $P=300$ and $D=1600$, so that
the pan arm is the same controller as the tilt arm and not a separately
chosen one. The pan gains actually applied are therefore $P=240$ and
$D=1280$, and the Sugeno controller ran at $K_1=0.313$ and $D=0.880$.
`s8_pan_A.log` and `s8_pan_B.log`, step IAE in pixel seconds, session one /
session two.

| arm | 40 px | 60 px |
|---|---|---|
| PID | 10.9 [10.7, 10.9] / 11.5 [11.0, 12.0] | 11.4 [11.0, 11.9] / 12.4 [11.6, 12.5] |
| Sugeno v3, $K_i=0$ | 8.8 [8.8, 9.6] / 9.6 [9.0, 9.6] | 10.8 [10.6, 12.3] / 11.1 [10.3, 11.9] |
| Sugeno v3, $K_i=0.004$ | 8.6 [8.5, 9.5] / 10.3 [9.4, 10.4] | 11.6 [11.3, 11.9] / 12.8 [12.6, 13.3] |
| Sugeno v1, shipped | 27.1 [21.7, 32.4], 4 of 5 converged / 31.3 [30.7, 31.5] | 26.6 [24.8, 32.6] / 22.1 [20.3, 27.5] |

### Pan-axis ramps

Log `s9_pan_ramps.log`, six arms, three rates, three legs per cell, median lag
in pixels.

| arm | 20 px/s | 40 px/s | 60 px/s |
|---|---|---|---|
| PID | 5.0 | 6.0 | 8.0 |
| PID with integral | 0.0 | 1.0 | 2.0 |
| PID with fractional carry | 2.0 | 4.0 | 6.0 |
| Sugeno v3, $K_i=0$ | 2.0 | 3.0 | 4.0 |
| Sugeno v3, $K_i=0.004$ | 1.0 | 2.0 | 3.0 |
| Sugeno v1, shipped | 13.0 | 16.5 | 19.0 |

The pan axis behaves like the tilt axis. The fuzzy controller tracks a
constant pan rate 2 to 4 px better than the plain PID, the integral arm of the
PID reaches a lag of 0, 1 and 2 px, which is one pixel better than the fuzzy
controller with its own integral, and the shipped controller is three times
worse than the plain PID.

The pan picture is the mirror image of the tilt picture, and the metric decides
what it says. On the full-window integral the Sugeno controller is 19 and 17
percent better at 40 px, with probabilities of 0.008 and 0.10, and level at
60 px. On the transient integral over the first 300 ms the PID is better in
every pan cell, by 9 to 50 percent, with probabilities of 0.008 in the cells
at 60 px. The reason is the tail. The PID's pan error stays outside the fixed
5 px band for 1.6 to 2.7 s, the Sugeno controller for 0.18 to 0.24 s, and the
full-window integral charges for that tail while the transient integral does
not.

## 11. The noise floor of the bench

Change in the median step IAE of the same cell between the two sessions, as a
percentage of the first session.

| arm | 20 px | 40 px | 60 px |
|---|---|---|---|
| PID | $+5.4$ | $-11.7$ | $+3.0$ |
| Sugeno v3, $K_i=0$ | $-26.1$ | $-20.4$ | $-12.0$ |
| Sugeno v3, $K_i=0.004$ | $+3.0$ | $+23.7$ | $-58.9$ |
| Sugeno v1, shipped | $+35.1$, 1 clean run | $+6.6$ | $+1.8$ |

The PID repeats to within 12 percent and the Sugeno controller without the
integral to within 26 percent. The cell with the gated integral enabled at
60 px moves by 59 percent, which is a warning rather than a noise floor, since
its interquartile range in one session is 6.5 to 15.5. The published version
quoted a session-to-session spread of 20 to 35 percent, measured across four
sessions and two object positions. With the object fixed the floor of this
bench is 12 percent at the worst cell of the arms that matter and 26 percent
for the Sugeno controller, which is of the same order as the gaps being
measured. That is why no difference between the two tuned controllers is
called a result.

## 12. The power statement

From `tools/power_statement.py`. The exact two-sided Mann-Whitney test with
five runs against five runs cannot return a probability below 0.0079. The
power was simulated with the dispersion measured on the bench, drawing
lognormal samples with the coefficient of variation of each cell.

| true difference | power, median cell (16.1 percent) | power, worst cell (21.1 percent) |
|---|---|---|
| 10 percent | 0.16 | 0.11 |
| 20 percent | 0.48 | 0.31 |
| 30 percent | 0.80 | 0.57 |
| 40 percent | 0.95 | 0.78 |
| 50 percent | 0.99 | 0.92 |

The 30 percent decision threshold of the protocol is therefore also the
resolution limit of the test at the median dispersion of this bench, and a
null result in this paper means that a 30 percent difference would have been
found with 80 percent probability in a typical cell and with 57 percent
probability in the worst cell.

## 12b. The power of the rule as applied

Reader: `tools/analyse_v3.py`. The statement above is the power of the single
exact test in one order. The protocol's actual rule is stronger: a difference
counts only if the gap exceeds 30 percent and the two controller orders agree,
which requires the exact test to reject in each of them. Simulating the rule
with five runs against five runs per order and 6000 trials per point gives the
power below.

| true difference | power, median cell (16.1 percent CV) | power, worst cell (21.1 percent CV) |
|---|---|---|
| 30 percent | 0.24 | 0.22 |
| 35 percent | 0.65 | 0.53 |
| 40 percent | 0.94 | 0.83 |
| 45 percent | 1.00 | 0.97 |
| 50 percent | 1.00 | 1.00 |

At the worst dispersion of the arms that matter, a coefficient of variation of
30 percent, the rule reaches 0.57 at 40 percent and 0.80 at 45 percent. The
protocol therefore resolves a difference of about 40 percent. The 30 percent
threshold is a floor below which no difference is called a result, not the
resolution of the rule.

## 12c. The offset-corrected step IAE

Reader: `tools/analyse_v3.py`. The full-window step IAE charges every
controller for its resting offset over the 2.7 s that follow the 300 ms
transient. The offset-corrected value is the cell's median full-window IAE
minus the cell's median resting error times 2.7 s. It is a decomposition of
the medians, not a new random variable, so it has no interval of its own.

| step | order | PID | PID with carry | gap |
|---|---|---|---|---|
| 20 px | one | 1.41 | 2.29 | -62.9 percent |
| 20 px | two | 3.04 | 1.93 | +36.6 percent |
| 40 px | one | 6.65 | 5.69 | +14.5 percent |
| 40 px | two | 5.44 | 6.14 | -12.8 percent |
| 60 px | one | 6.36 | 8.86 | -39.4 percent |
| 60 px | two | 5.26 | 8.99 | -70.8 percent |

At 20 px the full-window carry gap is +44 and +45 percent, but the transient
gap is +4 and +10 percent, and the offset-corrected gap reverses sign between
the orders. The full-window separation at 20 px is therefore a resting-offset
effect and not a step-rejection effect.

## 12d. Sensitivity of the comparison to the ladder selection

Reader: `tools/analyse_v3.py`. The rule selects $P=300$, $D=1600$ for the PID
with a ladder sum of 18.6 px s. The next two compliant cells sum to 21.8 and
21.2 px s, a margin of 14 to 17 percent, and the noise floor of the arms that
matter is 12 percent for the PID and 26 percent for the Sugeno controller, so
the selection is a choice inside the noise. Using the ladder medians of every
compliant PID cell against the selected Sugeno cell gives the gaps below, the
gap being the Sugeno IAE minus the PID IAE as a percentage of the PID median.

| PID cell | 40 px gap | 60 px gap | PID sum |
|---|---|---|---|
| $P=300$, $D=1600$, selected | -14.1 percent | -4.2 percent | 18.6 |
| $P=300$, $D=1300$ | -22.7 percent | +25.0 percent | 21.8 |
| $P=350$, $D=1300$ | +3.3 percent | +6.0 percent | 21.2 |

Every compliant PID cell leaves both gaps inside 25 percent, below the 30
percent threshold, and the sign changes between the two steps for two of the
three cells. The conclusion does not depend on which compliant PID cell the
rule selects.

In the other direction, the selected Sugeno cell is the only compliant Sugeno
cell that is level with the PID at 60 px. The three alternatives, at $K_1=0.300$
with $D=0.900$, at $K_1=0.300$ with $D=1.100$ and at $K_1=0.391$ with
$D=0.900$, are 59.4, 62.6 and 68.1 percent worse than the PID at that step,
against 4.2 percent for the selected cell. The rule therefore selects the cell
that makes the comparison hardest for the PID, and the Sugeno selection
matters more than the PID selection.

## 12e. Matched proportional authority

Reader: `tools/analyse_v3.py`. The rule gave the Sugeno controller 33 percent
more proportional authority than the PID, because $K_1=0.391$ against
$P=300$, whose effective gain is 0.293. The PID at $P=400$ has an effective
gain of 0.391, the same as $K_1$, and both were measured at five repetitions
per cell in the artefact sessions.

| step | arm | IAE, order one / order two | settling, order one / order two | overshoot, order one / order two |
|---|---|---|---|---|
| 20 px | PID $P=400$ | 6.4 / 6.3 | 178 / 145 | 4 / 3 |
| 20 px | Sugeno $K_1=0.391$ | 4.9 / 4.6 | 146 / 131 | 4 / 3 |
| 40 px | PID $P=400$ | 9.5 / 9.0 | 340 / 325 | 16 / 17 |
| 40 px | Sugeno $K_1=0.391$ | 8.0 / 6.1 | 179 / 147 | 6 / 4 |
| 60 px | PID $P=400$ | 11.9 / 12.3 | 341 / 357 | 23 / 20 |
| 60 px | Sugeno $K_1=0.391$ | 12.9 / 14.3 | 162 / 162 | 5 / 5 |

The step IAE is not separated: the sign of the gap changes with the step. The
settling advantage survives, because the Sugeno controller settles faster at
every step in both orders and overshoots less at 40 and 60 px. The PID at
$P=400$ is outside the overshoot constraint of the rule, so this is a
mechanism test and not a head to head of two compliant controllers.


## 13. Computational cost

The sketch times the controller update on every frame and writes the result
into the log, so the cost is measured rather than estimated. Reader:
`tools/compute_cost.py`. Median over the tilt-axis frames of the session
eight step matrix.

| controller | median update | minimum | maximum | share of the 16.2 ms frame |
|---|---|---|---|---|
| PID | 32 microseconds | 32 | 40 | 0.20 percent |
| PID with integral | 32 | 32 | 44 | 0.20 |
| PID with fractional carry | 36 | 32 | 44 | 0.22 |
| Sugeno v1, shipped | 384 | 260 | 544 | 2.37 |
| Sugeno v3 | 516 | 356 | 712 | 3.19 |

The loop rate logged by the sketch is 61.5 to 61.8 frames per second in every
one of the six modes, because the loop is paced by the blocking camera call,
so the difference in cost does not reach the achievable rate.

## 14. The code audit of the shipped controller

Reader: `tools/shipped_flc_characteristics.py`, which evaluates the nine rules
of `FuzzyController.h` exactly as the library implements them.

- The static characteristic at zero rate is
  $\Delta u = \mathrm{sgn}(e)\lfloor 0.9 e^2 / 160 \rfloor$ for $|e| \le 160$.
  The output is exactly zero for every error up to 13 px and equals one unit
  at 14 px.
- The rate sets are defined on the raw error difference with breakpoints at 0
  and $\pm 100$ px per frame. The rate term is weighted at 0.2 and the output
  is truncated to an integer, so the rate contribution does not reach one
  servo unit until the error difference reaches 23 px per frame at zero error,
  20 px per frame at an error of 20 px and 26 px per frame at an error of
  60 px. The free-tracking rates on this rig have a 99th percentile of 3 to
  8 px per frame, so the rate channel of the shipped controller contributes
  nothing at the rates this plant produces.

Reader: `tools/flc_shape_factor.py`, which evaluates the shape factor
$S(e,\Delta e)$ of the third design in closed form from the nine dimensionless
factors written inline in `FuzzyControllerV3.h`, at $e_{\max}=104$ px and
$\Delta e_{\max}=8$ px per frame.

$S$ runs from 0.30 to 2.40 over the clamped input plane. With the selected
$D=1.100$ the equivalent derivative gain $D S$ runs from 0.33 to 2.63 servo
units per pixel per frame, against the constant 1.563 of the tuned PID. The
fuzzy controller is therefore 4.7 times weaker than the linear controller
where the error is small, and 1.7 times stronger in the one corner where a
large error is closing.

## 15. Numbers that must not reappear

These came from an earlier draft and are not measurements of this rig. If any
of them appears in the manuscript it is an error.

1.82 s and 1.20 s settling, 0.94 s and 0.71 s rise, 28 px and 16 px overshoot,
41 percent, 34 percent, 40 to 52 percent, 92 percent success rate, 50 ms frame
period, 1 percent compute budget, 176 microseconds, 84 and 128 bytes of SRAM,
35 to 46 percent, 23 percent, 41.8, 45.2, 46.7, 49.9, 30.2, 32.8, 37.8, 48.9.

## 16. What this record does not establish

- One rig, one camera, one laboratory, one object position.
- The bias injection is a software displacement of a stationary target, so the
  measurements describe the control loop and not the detector under motion.
- The 20 px step is close to the resolution limit, with 1 to 2 px per frame of
  detection noise against a 20 px step.
- The derivative gain of both controllers is at the top of the ladder the
  firmware offers, so no better cell could be measured without editing the
  build.
- The shape factor is evaluated from the implementation, which is exact, and
  attributed to the plant behaviour, which is an inference.
- The pan axis was measured for steps and, in session 9, for ramps; no cross
  axis coupling experiment was run at the fixed position.
