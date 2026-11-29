# Contract change record — tracker / manipulator split (#37)

**Date:** 2026-11-29 · **Decision:** #37 (`contract/decisions_log.md`) ·
**Version:** 1.1.5 → **1.2.0** (MAJOR: breaking interface change) ·
**Intended tag:** `contract-v1.2.0` — **not created**; pending two-approval review.

This file is the change record for the owner decision of 2026-11-29. It is not
itself a gate: the gates are in `contract/system_contract.md` and
`contract/decisions_log.md`.

---

## 1. What changed

BRD-01 (tracker) and the manipulator become **independent systems with no
electrical connection**.

| Function | Before (1.1.5) | After (1.2.0) |
|---|---|---|
| Pose solve | FPGA (unchanged) | FPGA (unchanged) |
| Pose transport | FPGA/PL → Pico over `J123` UART | FPGA → host PC over the existing USB-C host port `J124`, ≥100 Hz, pose + validity + age |
| Motion processing (scaling, limits, coordinate mapping) | Pico / PL split | PC host software |
| Tremor filtering (≥20 dB at 6–12 Hz, ≤3 dB below 1 Hz) | PL/follower | PC host software |
| Logging | Host + follower | PC host software |
| Setpoint to follower | Pose over `J123` | PC → Pico 2 over the Pico's own USB CDC, ≥100 Hz |
| arm stop | BRD-01 hardware latch (`PICO_STOP_N`) | Pico local stop on stale setpoint (>50 ms) or missing heartbeat (100 ms) |
| Latency | ≤20 ms off / ≤100 ms on | unchanged numbers, now **end-to-end PC→Pico** |
| ICD | `contract/icd/pico_link.md` = BRD-01 ↔ Pico | same file repurposed in place = PC ↔ Pico 2 USB CDC |

BRD-01 hardware consequences (executed by the hardware stream, not here):
`J123` and the whole arm-stop latch (`U751`–`U755`, `SW750`, `R750`–`R754`,
`C755`) are deleted; `PICO_STOP_N`, `PICO_STOP_REQ_N` and `/power/ARM_Q` cease
to exist; `U4.P4` is freed. BRD-01 keeps DDS, ADC capture, Goertzel demod and
the LM/TRF pose solve, and the pose continues through any arm stop.

## 2. Why

The pose solve belongs on the FPGA for deterministic timing (the 8.633 ms
period, common-clock integer-J, parallel filament kernel — see
`fpga_vs_mcu_compute_budget.md`). Motion processing, tremor filtering and
logging are not hard real-time at the FPGA deadline and need the host's magnified
view and calibration UI anyway. Putting them on the PC removes a board-to-motor
cable, the arm-stop latch and the electrical coupling between a 15 V current-loop
board and the motor stages. The tracker keeps running independently, so an arm
stop cannot disturb the field or the pose stream.

## 3. What this supersedes

- The `AGENTS.md` **"Full-FPGA pose / no PC-side solver"** lock (2026-10-12):
  only its *motion-processing ownership* half is superseded. The pose solve
  stays on the FPGA; there is still no PC-side pose solver and no MATLAB-in-loop.
- `contract/icd/pico_link.md` §1 "PL solves the pose / PL→Pico pose": the
  pose-origin and transport half is superseded; the file is repurposed in place.
- Decision **#30**'s "PL → Pico pose" and BRD-01 latch half of the STOP story:
  the arm-only STOP scope, ≤100 ms and "field/pose continue" survive; the
  hardware latch and `J123` path do not.
- It does **not** move the pose solve off the FPGA, and does **not** change
  decision **#26** (PS-less Artix-7 on BRD-01) or **#31** (power tree v2).

## 4. Blast radius

- `contract/`: VERSION, CHANGELOG, decisions_log #37, SC-08 path/ownership,
  SC-10 host-side filter owner, ICD repurposed, manipulator requirements' pose
  origin.
- `fpga/`, `software/`: pose output to host; host owns filter/log/setpoint.
- `robot-arm/`: follower connects to the PC, not BRD-01; `J123` pin table removed.
- `docs/phase2/`, `docs/handoff/`: flow charts, timing/latency gates, compute
  justification and handoffs state the new path.
- `hardware/**`, `docs/phase2/system_schematic.md`, `docs/phase2/brd01_*`,
  `docs/handoff/brd01_io_handoff*` — **owned by the hardware stream**; this
  record documents their expected deletion of `J123` and the latch only.

## 5. Open verification (not design choices)

- End-to-end latency: 2.133 ms acquisition + USB-up + host filter + USB-down +
  Pico ≤20 ms filter-off / ≤100 ms filter-on — measure, do not assume the old
  FPGA-only ≈9.1 ms figure still covers it.
- Host tremor filter: ≥20 dB at 6–12 Hz and ≤3 dB below 1 Hz, measured at the
  tool with a sine sweep.
- Pico local stop ≤100 ms on stale setpoint (age >50 ms) and on missing
  heartbeat (100 ms); confirm field and pose on BRD-01 are unaffected.
- Pose stream ≥100 Hz including validity and age over `J124`; setpoint stream
  ≥100 Hz over the Pico USB CDC.
- Contract release needs two approvals (interface owner on each side + contract
  owner), then the arm repo must re-pin to `contract-v1.2.0`.
