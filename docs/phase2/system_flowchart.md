# Phase 2 — System flow chart (Rev A)

**Status (2026-11-25): Rev A design-review draft, 2026-10-27 — historical point in
time, kept for the report record.** Locked decisions since then win where they
conflict: #19 (one DAC80508), #25 (one four-layer BRD-01), #26 (PS-less
XC7A35T-1FTG256C), #27 (FG-01 = eight 79 µH / 2.9 Ω coils) and #28 (XO-direct
clock); BRD-01 rails follow the adopted `power_tree_v2.md` (decision #31,
superseding the #20 part list).
Layer count amended 2026-11-28 to 6 (decisions_log #36); the #25 wording above is historical.
**Decision #37 (2026-11-29)** makes the tracker and manipulator electrically
independent: the FPGA streams pose to the PC over `J124`, the PC filters/scales/logs
and streams a setpoint to the Pico over the Pico's own USB CDC. `J123` and the arm
latch are deleted. The point-in-time notes below are kept as history; the #37 notes
and the revised §2/§5/§6/§7/§9 diagrams win where they conflict.
BRD-01 has no relay E-stop, no `+5V` rail and **no arm link**; the field rail is
`+15V_FUSED`. Current rails, pins and nets come from `docs/phase2/power_tree_v2.md` and
`docs/phase2/brd01_wiring_manifest.md` (historical for the deleted arm link). Test gates
are in `design_order.md`.

**Drawing standard.** The report version must follow IEEE 315 / IEC 60617 for
symbols and signal flow (left-to-right signal, top-to-bottom power, red dashed
faults, blue dashed calibration). The Mermaid diagrams below are the source
for the drawing; the EDA schematic is `system_schematic.md`.

**One-line summary (#37).** 8 coils transmit 8 tones; one pen coil receives the sum;
the AD7768-4 digitizes 4 channels on one clock; the FPGA demodulates and solves 5-DOF
and streams pose (x,y,z,θ,φ + validity + age) to the PC over `J124`; the PC filters
tremor, scales/maps/logs and streams the setpoint to the Pico over its own USB CDC;
the Pico halts the follower locally on a stale setpoint (>50 ms) or missing heartbeat
(100 ms). BRD-01 has no arm connection; its field and pose continue through any arm
stop (driver rail unswitched).

---

## 1. L0 — Context

```mermaid
flowchart LR
  H["Operator hand"] --> P["Pen B<br/>5-DOF coil"]
  P --> S["EM AccuBot<br/>controller + follower"]
  S --> V["Tracking volume<br/>150 mm cube<br/>100 mm precision core"]
  S --> F["Follower<br/>5 mm cube tool"]
  F --> W["Workpiece"]
  C["Camera ≥50x"] --> D["Display"]
  A["120 V 60 Hz"] --> M["Medical 15 V<br/>60 W adapter"]
  M --> S
  S --> L["Host PC<br/>filter / scale / log / calibration / viz"]
  E["Lab: 18–28 °C<br/>no metal within 150 mm"] -.-> S
```

| External | Interface | Value |
|---|---|---|
| Operator hand | Pen motion | ≤2 mm / ≤1°, ±45° pitch/yaw, no roll |
| Wall power | 108/120/132 V, 60 Hz | one medical 15 V/60 W adapter |
| Workpiece | Tool tip | 5 mm cube, ≤25 µm @100:1 |
| Camera/display | Magnified view | ≥50× |
| Host | USB-C `J124` + Pico USB CDC | pose stream + log ≥100 Hz, motion processing/filter, setpoint ≥100 Hz, calibration UI, viz; no pose solve (#37) |
| Environment | Lab | 18–28 °C, 30–60 % RH, no metal within 150 mm |

---

## 2. L1 — System blocks and flows

```mermaid
flowchart LR
  subgraph FG["1 Field generator"]
    C8["8-coil PCB<br/>70 mm square, 25 T<br/>30×30 cm"]
  end
  subgraph DRV["1b Driver + DDS"]
    DDS["FPGA DDS<br/>8 tones"] --> DAC["DAC80508<br/>199.805 kSPS"]
    DAC --> AMP["8× LMH6321<br/>constant current"]
    AMP --> CS["R_store + summer<br/>peak comparators"]
  end
  subgraph PEN["2 Pen + front end"]
    PC["Coil B air<br/>319 T, 804 µH"] --> INA["INA163<br/>G=35"]
    INA --> FD["ADA4940-2<br/>G=2, VCM"]
    FD --> ADC["AD7768-4<br/>4 ch, 24 bit<br/>256 kSPS"]
  end
  subgraph FPGA["4 FPGA core"]
    CAP["Capture<br/>4 lanes, 8.192 MHz"] --> DEM["Goertzel<br/>8 tones × 4 ch"]
    DEM --> SOL["LM/TRF<br/>8×5, 800 filaments"]
  end
  subgraph HOST["6 Host PC (#37)"]
    FIL["tremor filter<br/>≥20 dB @6–12 Hz"] --> SCL["scaling / limits / map<br/>20:1–1000:1"]
    SCL --> LOG["log / calibration / viz"]
  end
  subgraph FOL["5 Follower"]
    PICO["Pico 2 follower<br/>+ local stop watchdog"] --> STG["XYZ stage<br/>+ camera"]
  end
  subgraph PWR["7 Power / safety"]
    AD["15 V medical"] --> RAIL["+15V_FUSED, +6V, +3.3V<br/>+5V_EXC, +5VA, ±12VA"]
    WD["host heartbeat + Pico watchdog"] --> PICO
  end
  DDS -- "8 FTW" --> AMP
  AMP -- "150/250 mA RMS" --> C8
  C8 -- "B 0.1–5.76 µT" --> PC
  ADC -- "32.768 Mbit/s" --> CAP
  CS -- "Ch0 Y_I" --> ADC
  SOL -- "pose + validity + age<br/>115.8 Hz, J124" --> FIL
  SCL -- "filtered setpoint ≥100 Hz<br/>Pico USB CDC" --> PICO
  SOL -- "status/fault" --> LOG
  AD --> DDS
  AD --> ADC
  AD --> CAP
```

| Block | Owns | Key interface | Recommendation |
|---|---|---|---|
| 1 FG | 8-coil PCB, geometry, guard | B field per tone | FG-01, SC-04b |
| 1b Driver/DDS | one DAC80508 (8 ch), 8 current loops, current sense | I drive, \(Y_I\) | DRV-01/02/08, D3-A |
| 2 Pen/FE | Coil B, INA163, ADA4940-2 | \(V_s\), differential out | PEN-02, FE-01/04 |
| 3 ADC | AD7768-4, 4 ch, 4 lanes | 32.768 Mbit/s | SC-05, ADC-05 |
| 4 FPGA | DDS, capture, demod, solve; pose output | pose + validity + age, 115.8 Hz over `J124` | DIG-01…06 |
| 5 Follower | Pico 2, XYZ stage, camera, local stop | setpoint/status over Pico USB CDC | RQ-M1…M17 |
| 6 Host (#37) | motion processing, tremor filter, scaling, log, calibration UI, viz | filtered setpoint ≥100 Hz; no pose solve | SC-08/SC-10 |
| 7 Power/safety | adapter, rails, host heartbeat + Pico watchdog (no arm latch) | local stop, faults | C1, DRV-05/07 |

---

## 3. L2 — Field generation and driver

```mermaid
flowchart LR
  XO["32.768 MHz XO"] --> DIV["FPGA clock<br/>PLL ×3, ÷2, ÷164, ÷128"]
  DIV --> DDS8["8× DDS<br/>32-bit FTW"]
  DDS8 --> LUT["4096×16 sine LUT<br/>amp/phase per tone"]
  LUT --> SPI["SPI 49.152 MHz<br/>8×24-bit"]
  SPI --> D8["DAC80508<br/>16 bit, 8 ch"]
  D8 --> REC["LTC1563-2<br/>4th-order 60 kHz"]
  REC --> ERR["error amp<br/>mid-rail bias"]
  ERR --> BUF["LMH6321<br/>+15 V, 300 mA"]
  BUF --> CPL["100 µF<br/>AC coupling"]
  CPL --> COIL["FG coil<br/>79 µH + 2.9 Ω (decision #27)"]
  COIL --> RS["R_store<br/>1 Ω"]
  RS --> SUM["summer<br/>×2.0103"]
  SUM --> ADC0["AD7768 Ch0<br/>Y_I"]
  RS --> CMP["peak comparator<br/>overcurrent"]
  CMP --> FAULT["fault / disable"]
  FAULT --> BUF
```

**Signal values (150 mA prototype / 250 mA nominal / 500 mA max):**

| Point | 150 mA | 250 mA | 500 mA |
|---|---|---|---|
| Coil current | 150 mA RMS | 250 mA RMS | 500 mA peak max |
| Coil voltage at 34 kHz | 2.26 V RMS | 3.77 V RMS | 7.55 V peak |
| \(R_{store}\) voltage | 0.15 V RMS | 0.25 V RMS | 0.50 V peak |
| Summer per tone | 0.30 V RMS | 0.50 V RMS | 1.0 V peak |
| LMH6321 dissipation (8 ch, +15 V) | ~13 W | ~22 W (no cap) | not continuous |
| Recommended first test | **150 mA** | 250 mA fallback | short-term only |

The 8 tones are one per coil, ascending in `fSysSetup.m` order:
20, 22, 24, 26, 28, 30, 32, 34 kHz. The FG-1 field map may reassign the weakest
coil to 34 kHz; the tone set and spacing do not change.

---

## 4. L2 — Pen, front end, ADC

```mermaid
flowchart LR
  COIL["Coil B<br/>319 T, 11/14.1 mm<br/>8.6 Ω, 804 µH"] --> PROT["ESD / protection<br/>AC coupling"]
  PROT --> INA["INA163<br/>G=35, ±12 V"]
  INA --> FD["ADA4940-2<br/>G=2, VCM=2.5 V"]
  FD --> RC["RC 20 Ω / 470 pF<br/>100 pF"]
  RC --> ADC["AD7768-4 Ch1<br/>±4.096 V, 24 bit"]
  REF["ADR434 4.096 V"] --> ADC
  VCM["ADC VCM"] --> FD
  CLK["32.768 MHz"] --> ADC
  ADC --> LANE["4 DOUT lanes<br/>DCLK 8.192 MHz"]
  LANE --> CAP["FPGA capture"]
```

**Signal budget at the pen (coil B, 150 mm/B):**

| Tone | Field (weakest) | \(V_s\) | ×35 INA | ×2 diff | ADC |
|---|---|---|---|---|---|
| 20 kHz | 0.10 µT | 0.496 mV | 17.4 mV | 34.7 mV | 17 bits |
| 34 kHz | 0.10 µT | 0.843 mV | 29.5 mV | 59.0 mV | 16 bits |
| 20 kHz (strongest) | 5.76 µT | 28.6 mV | 1.00 V | 2.00 V | 49 % FS |
| 34 kHz (strongest) | 5.76 µT | 48.6 mV | 1.70 V | 3.40 V | 83 % FS |

The 70× chain keeps the strongest 34 kHz tone below ±4.096 V and the weakest
tone at 16–17 effective bits. The current-sense Ch0 is the \(Y_I\) reference;
the reference-sensor Ch3 is a fixed coil at the FG edge (D3-A).

---

## 5. L2 — FPGA pipeline

```mermaid
flowchart LR
  DRDY["DRDY 256 kHz"] --> CNT["frame counter<br/>512"]
  CNT --> PP["ping-pong BRAM<br/>4 ch × 512 × 32 bit"]
  PP --> G["Goertzel<br/>32 tones"]
  G --> IQ["I/Q + timestamp"]
  IQ --> CAL["κ / A_sens<br/>zOffset"]
  CAL --> LM["LM/TRF<br/>8×5"]
  LM --> POSE["pose x,y,z,θ,φ<br/>+ validity + age"]
  POSE --> HOST["PC over J124<br/>≥100 Hz"]
  HOST --> KAL["tremor filter<br/>PC, #37"]
  KAL --> SCL["scale / limits / map<br/>PC"]
  SCL --> SET["filtered setpoint<br/>Pico USB CDC"]
  SET --> CMD["Pico step/dir command"]
  POSE --> LOG["PC pose log ≥100 Hz"]
  LM --> STAT["status<br/>tracking / clamped / stopped / fault"]
  STAT --> HOST
```

| Stage | Owner | Rate | Latency | Output |
|---|---|---|---|---|
| Capture | FPGA | 256 kSPS/ch | 2.000 ms frame + 0.133 ms ADC | 4 × 512 × 32 bit |
| Demod | FPGA | 115.8 Hz | 0.500 ms | 8 complex \(Y_V\), 8 \(Y_I\) |
| Solve | FPGA | 115.8 Hz | 5.000 ms | 5-DOF pose |
| Pose output | FPGA | 115.8 Hz | 8.633 ms | pose + validity + age over `J124` |
| Tremor filter | PC (#37) | ≥100 Hz | part of ≤100 ms end-to-end | filtered pose |
| Scale / limits / map | PC (#37) | ≥100 Hz | <0.1 ms | filtered setpoint |
| Log | PC (#37) | ≥100 Hz | timestamped | pose/status record |

The FPGA pose pipeline is 8.633 ms = 115.8 Hz; its 10 ms / 100 Hz requirement has
1.367 ms margin. The **end-to-end** path adds USB up + host filter + USB down + Pico
(2.133 ms acquisition + those terms): **≤20 ms filter-off / ≤100 ms filter-on**,
stop ≤100 ms (#37). The old ≈9.1 ms filter-off figure was FPGA-only and requires
bench verification for the full path. See `dig6_requirements.md` for the FPGA budget.

---

## 6. L2 — Follower and host

```mermaid
flowchart LR
  SET["filtered setpoint<br/>≥100 Hz Pico USB CDC"] --> PICO["Pico 2 follower<br/>step/dir + local stop"]
  PICO --> XYZ["XYZ stage<br/>MicroManipulatorStepper"]
  XYZ --> TIP["tool tip<br/>5 mm cube"]
  CAM["camera ≥50x"] --> VIEW["display"]
  TIP --> CAM
  POSE["pose + status over J124"] --> HOST["PC<br/>filter / scale / log / calibration / viz"]
  HOST --> CAL["κ / A_sens / current"]
  CAL --> FPGA["FPGA calibration regs"]
  HOST -- "heartbeat 100 Hz" --> PICO
  WD["Pico local watchdog<br/>stale >50 ms / heartbeat 100 ms"] --> PICO
```

**Follower states:** `IDLE` → `ENGAGED` (hand in volume, tracking valid) →
`CLAMPED` (hand speed >50 mm/s) → `STOPPED` (stale setpoint >50 ms, lost heartbeat
100 ms, tracking lost, jump >10 mm, overcurrent, overtemp) → `IDLE` after re-engage.
`TILT_STALE` holds the last good tilt and keeps XYZ if valid. Stop ≤100 ms; under
#37 it is enforced by the Pico over its own USB CDC — there is no BRD-01 arm latch.

---

## 7. L3 — Timing and clock

```mermaid
sequenceDiagram
  participant XO as 32.768 MHz XO
  participant ADC as AD7768-4
  participant FPGA as FPGA
  participant PC as Host PC
  participant PICO as Pico 2
  XO->>ADC: MCLK 32.768 MHz
  XO->>FPGA: DDS clock 32.768 MHz
  ADC->>FPGA: DRDY ×512 (2.000 ms)
  FPGA->>FPGA: demod 0.500 ms
  FPGA->>FPGA: solve 5.000 ms
  FPGA->>PC: pose + validity + age (115.8 Hz, J124)
  PC->>PC: tremor filter + scale/limits/map
  PC->>PICO: filtered setpoint (≥100 Hz, Pico USB CDC)
  Note over FPGA: pose pipeline 8.633 ms, 1.367 ms margin
  Note over PC,PICO: end-to-end ≤20 ms off / ≤100 ms on (#37)
```

| Clock | Divide | Rate | Destination |
|---|---|---|---|
| XO | ÷1 | 32.768 MHz | ADC MCLK, FPGA DDS |
| SCLK | PLL ×3 then ÷2 | 49.152 MHz | DAC80508 |
| DAC update | ÷164 | 199.805 kSPS | 8 DAC words |
| ADC ODR | ÷128 | 256 kSPS | 4-channel frames |
| Frame | N=512 | 2.000 ms | integer-J window |

The exact FTWs are in `dig6_requirements.md` §1. The 2 kHz tones are
\(k\cdot262144\) in a 32-bit accumulator; no fractional word, no beat.

---

## 8. L3 — Calibration flow

```mermaid
flowchart TD
  H["Helmholtz coil<br/>known B"] --> A["A_sens(f) = V/B<br/>per tone"]
  G["7×7 grid<br/>85.6 and 152 mm"] --> K["κ per coil/tone<br/>+ zOffset fit"]
  I["current-sense Ch0<br/>I_out per tone"] --> K
  A --> K
  K --> V["98-point RMS<br/>Eq.7.10"]
  V -->|pass| S["store calibration record<br/>version + date"]
  V -->|fail| R["re-map field<br/>adjust gain/current"]
  S --> RUN["run / log"]
  RUN --> DRIFT["periodic κ check<br/>18–28 °C"]
  DRIFT -->|drift| K
```

Calibration does not need an extra ADC: Ch0 gives the per-tone current, the
Helmholtz coil gives \(A_{sens}(f)\), and the 7×7 grid gives κ/zOffset. The
record is versioned and loaded at boot.

---

## 9. L3 — Fault and stop flow

```mermaid
flowchart TD
  T["TRACKING"] -->|hand speed >50 mm/s| C["CLAMPED"]
  T -->|out of volume / tracking lost| W["watchdog ≤100 ms"]
  T -->|overcurrent / overtemp| F["fault latch"]
  T -->|stale setpoint >50 ms / heartbeat lost| E["Pico local stop ≤100 ms"]
  T -->|tilt >45° or >90°/s| TS["TILT_STALE<br/>hold last tilt, keep XYZ"]
  C -->|speed normal| T
  W --> S["STOPPED<br/>brakes, require re-engage"]
  F --> S
  E --> S
  S -->|reset / re-engage| I["IDLE"]
  I -->|hand in volume| T
  TS -->|tilt valid| T
```

| Fault | Detect | Action | Time |
|---|---|---|---|
| Arm STOP | stale setpoint (>50 ms), host request, limit or fault | Pico local stop; `+15V_FUSED` stays live, BRD-01 field/pose continue | ≤100 ms |
| Tracking lost | no valid pose / out of volume | stop follower, flag | ≤100 ms |
| Overcurrent | per-coil peak comparator | disable channel, flag | <1 ms |
| Overtemp | board/coil sensor | disable, flag | ≤100 ms |
| Software hang | watchdog | stop follower, flag | ≤100 ms |
| Comm loss | host/Pico heartbeat | stop follower, flag | ≤100 ms |

Under #37 there is no BRD-01 arm latch and no `J123`: the Pico stops locally on a
stale setpoint (>50 ms) or a missing heartbeat (100 ms) over its own USB CDC. The
FPGA is electrically independent of the follower; its field, DDS/DAC and pose
continue through any arm stop (#30/#37). There is no relay E-stop, no `ESTOP_STATUS`
net and no opto-isolated status net on BRD-01.

---

## 10. Traceability to the report

| Report figure | This document | Also in |
|---|---|---|
| L0 context | §1 | `README.md` §2 |
| L1 system | §2 | `design_order.md` §1 |
| Field/driver | §3 | `driver_power_requirements.md` |
| Pen/FE/ADC | §4 | `frontend_requirements.md`, `adc_interface_closure.md` |
| FPGA pipeline | §5 | `dig6_requirements.md` |
| Follower/host | §6 | `manipulator_requirements.md` |
| Timing | §7 | `tone_plan.md`, `dig6_requirements.md` |
| Calibration | §8 | `calibration_tooling.md` |
| Fault/stop | §9 | `driver_power_requirements.md` §6 |

**Open at the drawing level:** connector pin detail and enclosure cut-outs.
Rev A signal levels are historical; the captured BRD-01 netlist is authoritative
for pins and nets.
