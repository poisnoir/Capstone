# EM AccuBot — current signal chains

Design review draft for the BRD-01 150 mA RMS prototype. The component numbers
follow the current [KiCad pin register](../../hardware/brd-01/kicad/pin-register.csv).
The tracker, host and follower behavior follows [decision #37 and the Pico ICD](../../contract/icd/pico_link.md).
Rates and thresholds are design values. See the [qualification record](brd01_qualification.md)
for bench checks still open.

## Changes to the Drive figures

| Drive figure | What to carry forward | What to update |
|---|---|---|
| [System block diagram](https://drive.google.com/file/d/1v0Ty3y6560IQv8GbhEEOtewg2DRZPjJ-/view) | Operator inputs, tool motion and magnified visual feedback | Label stylus tracking as BRD-01 with external FG-01 and pen. Label motion processing as host PC and manipulator control as Pico 2. Route pose logging through the host. Show the tracker fault and follower stop at their respective owners. |
| [EM tracker overview](https://drive.google.com/file/d/17DKy4-wEIUIQ4LkNjTKxSiI-QYwtAwkv/view) | Electromagnetic coupling, shared oscillator and current-sense branch | Replace the direct pose/STOP/heartbeat arrow to the Pico with two USB links through the host. Update the power callouts to the prototype rail names and draw the tracker board boundary around excitation, receiver and FPGA. |
| [Field generator subsystem](https://drive.google.com/file/d/1NLyD3XN6tPGUP7LlcXWu1Tb54wVhr0dx/view) | DDS, DAC, reconstruction, power driver and field path | Expand one of the eight loops. Draw the shunt feedback, measurement summer and overcurrent branches from the same sense amplifier. Label DAC TRIGGER and ADC START/SYNC as distinct controls. |
| [Receiver subsystem](https://drive.google.com/file/d/10XRnemZSTW9bLNrEHHjcqz8GBe_jNOhA/view) | Protection, preamp, differential driver, ADC and lane capture | Label all four inputs and their population, show the reference buffer/switch and VCM, and label configuration, clock and data directions. |

## Excitation, field and current readback

```mermaid
flowchart LR
  FPGA["U503 Artix-7<br/>8 phase accumulators, sine LUT,<br/>amplitude and phase trim"]
  DAC["U303 DAC80508<br/>8 outputs, 16 bit"]
  LPF["U701 LTC1563-2<br/>60 kHz reconstruction"]
  ERR["U702 OPA192<br/>compensated loop amp"]
  BUF["U703 LMH6321<br/>current buffer"]
  CAP["C701<br/>22 µF series coupling"]
  COIL["FG-01 coil 1<br/>J601 drive and return"]
  SH["1 Ω effective shunt<br/>R703 ∥ R717"]
  RET["VMID_7V5<br/>loaded coil-return bias"]
  SENSE["U302A OPA2192<br/>differential shunt sense"]
  SUM["U305 OPA192 summer<br/>8 sense voltages, nominal −2× per input"]
  CMP["U704 TLV3201<br/>positive-peak comparator"]
  BUS["SN74LVC2G07<br/>shared open-drain fault bus"]
  RX["Receiver Ch0<br/>measured current reference"]
  PEN["Passive pen coil"]

  FPGA -->|"49.152 MHz SPI, 8 data words + TRIGGER"| DAC
  DAC -->|"DAC channel 0 voltage"| LPF
  LPF -->|"AC-coupled, scaled command"| ERR
  ERR --> BUF --> CAP --> COIL
  COIL -->|"FG0_RETURN"| SH --> RET
  SH -->|"differential shunt voltage"| SENSE
  SENSE -->|"I_SENSE0, AC negative feedback"| ERR
  SENSE -->|"I_SENSE0; other seven channels repeat"| SUM
  SUM -->|"CURRENT_SUM"| RX
  SENSE --> CMP --> BUS
  BUS -.->|"DRIVER_FAULT_N to U503.R1"| FPGA
  COIL -.->|"magnetic coupling; all eight tones reach the pen"| PEN
```

- The drawing expands channel 0. Repeat it for channels 1–7 on J602–J608,
  with one tone per coil across 20, 22, 24, 26, 28, 30, 32 and 34 kHz.
  All eight DAC outputs update together at 199.805 kSPS. The prototype target
  is calibrated 150 mA RMS per coil. [DAC interface](../../contract/icd/dac_fpga.md) ·
  [Current loop review](brd01_150mA.md#current-loop-and-headroom)
- The LMH6321 uses the separate `BUFFER_VMID` bias and has its own analog current
  clamp. The comparator checks the positive peak and feeds the FPGA so it can
  inhibit excitation. Arm stop is handled locally by the Pico. [Routing handoff](../../hardware/brd-01/kicad/routing.md) ·
  [Pico ICD](../../contract/icd/pico_link.md#6-failsafe)

## Pen input, ADC and capture

```mermaid
flowchart LR
  I["CURRENT_SUM<br/>from driver"]
  P1["Coil B, pen 1<br/>J609 → J610 → J611"]
  P2["Pen 2, optional<br/>J613 → J614 → J615"]
  P3["Fixed reference coil<br/>J616"]
  IN1["Protection, input bias and AC coupling<br/>U404 INA163, nominal 35×"]
  IN2["Protection, input bias and AC coupling<br/>U406 INA163, nominal 35×"]
  IN3["Protection, bias and AC coupling<br/>U408 INA163, Ch3 front end DNP"]
  D0["U405A ADA4940-2, nominal unity<br/>differential RC"]
  D1["U405B ADA4940-2, nominal 2×<br/>differential RC"]
  D2["U407A ADA4940-2, nominal 2×<br/>differential RC"]
  D3["U407B ADA4940-2, nominal 2×<br/>differential RC"]
  ADC["U403 AD7768-4<br/>24 bit, 256 kSPS/channel"]
  XO["Y501 oscillator<br/>32.768 MHz"]
  REF["U401 ADR4540BRZ, 4.096 V<br/>U402 OPA192 buffer"]
  SW["U410 TS5A3159 switch<br/>U409 supervises +5VA"]
  FPGA["U503 Artix-7<br/>ADC control and 4-lane capture"]

  I --> D0 -->|"Ch0, actual coil current by tone"| ADC
  P1 -->|"PEN1_P/N"| IN1 --> D1 -->|"Ch1, moving pen"| ADC
  P2 -->|"PEN2_P/N"| IN2 --> D2 -->|"Ch2, enable with pen 2"| ADC
  P3 -.->|"REF_COIL_P/N"| IN3 -.-> D3 -.->|"Ch3, first-build DNP path"| ADC
  REF --> SW -->|"ADC_REF to REF1+ and REF2+"| ADC
  XO -->|"MCLK through R403, 33 Ω"| ADC
  XO -->|"shared FPGA clock"| FPGA
  FPGA -->|"SPI config, RESET, START and SYNC_IN"| ADC
  ADC -->|"DOUT0–3, DCLK 8.192 MHz, DRDY; SYNC_OUT return"| FPGA
```

ADC `VCM` feeds the ADA4940-2 common-mode inputs. Each ADC input pair has
series resistors and a common-mode/differential RC network. The FPGA uses the
4-lane data path at 32 bits per channel frame and 32.768 Mbit/s aggregate.
The shared XO sets the acquisition and DDS time bases. The ADC is started and
synced once, then the FPGA counts data-ready events.
[KiCad receiver and FPGA sheet index](../../hardware/brd-01/kicad/README.md#sheet-index) ·
[SC-05 to SC-07](../../contract/system_contract.md#1-locked-technical-contract)

## Samples, pose and follower motion

```mermaid
flowchart LR
  subgraph PL["BRD-01 · U503 Artix-7"]
    CAP["Lane capture and<br/>ping-pong sample buffers"]
    DEMOD["512 samples per window<br/>Goertzel at the eight tones"]
    SOLVE["Calibration coefficients<br/>+ filament model + LM/TRF"]
    UART["FPGA UART"]
    CAP --> DEMOD
    DEMOD -->|"Pen I/Q + Ch0 current I/Q,<br/>timestamp and status"| SOLVE
    SOLVE -->|"x, y, z, pitch, yaw + validity and age"| UART
  end
  BRIDGE["BRD-01<br/>U501 FT231XQ + J612 USB-C<br/>J124 in interface documents"]
  subgraph HOST["Host PC"]
    POSE["Receive and check pose"]
    MOTION["Tremor filter, scaling,<br/>coordinate mapping and limits"]
    LOG["Pose log and operating state"]
    POSE --> MOTION
    POSE --> LOG
  end
  subgraph ARM["Follower"]
    PICO["Pico 2 · own USB CDC<br/>local stop and watchdog"]
    DRV["Motor drivers"]
    TOOL["5-DOF follower and tool tip"]
    PICO -->|"step / direction"| DRV --> TOOL
    TOOL -->|"limits / position feedback"| PICO
  end
  VIEW["Camera and magnified display"]
  OP["Operator"]

  UART --> BRIDGE -->|"pose stream ≥100 Hz"| POSE
  MOTION -->|"setpoints ≥100 Hz; heartbeat and commands"| PICO
  PICO -->|"state, limits, encoder positions and faults ≥50 Hz"| LOG
  TOOL --> VIEW --> OP
  OP -->|"moves the pen"| CAPTION["Pen signal chain above"]
```

The Pico stops locally on invalid or stale commands (over 50 ms old),
a missing heartbeat for 100 ms, USB loss, stop request or a local limit/fault.
Tracker excitation and pose reporting continue through a follower stop.
A board-local tracker fault can inhibit DDS excitation. The HDL, host
algorithm and follower interfaces shown here represent design intent.
[Digital acquisition and processing](dig6_requirements.md) ·
[Pico ICD](../../contract/icd/pico_link.md)

## Power annotations for the report drawings

| Power branch | Signal-chain loads |
|---|---|
| 15 V adapter → J201 → fuse/EMI filter → `+15V_FUSED` | LMH6321 output stages and board power branches |
| `+15V_FUSED` → TPSM63604 → `+6V23` → separate TPS7A4701 rails | `+5V_EXC` for DAC80508 and LTC1563-2; `+5VA` for ADC analog, reference and ADA4940-2 |
| `+15V_FUSED` → F202 → TMR 6-2423WI → regulated ±15 V, with LT3045-1/LT3093 for ±12VA | Loop amplifier uses regulated +15 V and −12VA. Sense/receiver analog uses ±12VA. The converter input and output share GND in this revision. |
| FPGA digital rails and +3.3 V I/O | Artix-7, oscillator, logic and converter interfaces |
| Host USB and the follower's motor supply | Pico logic via the Pico USB cable; motor power stays in the follower system |

[Prototype power and startup design](brd01_150mA.md) ·
[BRD-01 routing handoff](../../hardware/brd-01/kicad/routing.md) ·
[Follower integration](../../robot-arm/INTEGRATION.md)
