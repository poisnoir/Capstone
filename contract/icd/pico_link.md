# PC ↔ Pico 2 link — interface control document

**Canonical location:** `contract/icd/pico_link.md` · **Contract version:** 1.2.0; intended tag `contract-v1.2.0` NOT created; two-approval review pending
**Status:** Rev C, 2026-11-29 — **repurposed in place** from the BRD-01 (PL) ↔ Pico 2 UART link to the **PC ↔ Pico 2 USB CDC** link by decision #37. Rev B (2026-11-26) and its `J123` pin table are historical and no longer apply.
**Owners:** PC side = host software (motion processing / filter owner: Amirmohammad); Pico side = follower firmware (arm team).
**Scope:** the minimum contract between the host PC and the follower. Encoding, framing and timing details are the implementers' choice as long as this document holds. **BRD-01 has no connection to the arm** — this ICD is not an FPGA interface.

---

## 1. Division of work (fixed, #37)

- The **FPGA solves the pose** and streams it to the PC over the existing USB-C host port `J124` (x, y, z, θ, φ + validity + age, ≥100 Hz). It has **no link to the Pico**. The pose solve does not move to the PC; there is no PC-side pose solver and no MATLAB-in-loop.
- The **PC owns motion processing** (scaling, limits, coordinate mapping), **tremor filtering** (≥20 dB at 6–12 Hz, ≤3 dB below 1 Hz), **logging**, and sends the filtered setpoint to the Pico at ≥100 Hz.
- The **Pico drives the follower**: step/dir, limits, homing, fault reporting and local stop. It is not the pose solver.

Why: the LM solve needs 0.6–0.7 GFLOP/s nominal (`fpga_vs_mcu_compute_budget.md` §3) and the RP2350 delivers ~0.15 GFLOP/s; the FPGA keeps the ADC capture and Goertzel regardless (~3 MB/s of raw ADC). Filtering, scaling and logging are not hard real-time at the FPGA deadline and belong with the host's magnified view and calibration UI. Removing the board-to-motor link removes electrical coupling between BRD-01's 15 V current loops and the motor stages.

## 2. Physical layer

| Item | Value |
|---|---|
| Interface | Pico 2's **own USB CDC** (virtual serial). The PC is the USB host; the Pico is the device. |
| Host side | Any PC USB port (or hub) on the host running the motion-processing software. Not `J124` — that port is the FPGA→PC pose stream. |
| Cable | Standard USB cable to the Pico, ≤1 m recommended. Signal and power share the USB cable; no separate logic supply. |
| Level | USB CDC; 3.3 V logic on the Pico side. RP2350 I/O is **not** 5 V tolerant. |
| Grounding | Pico ground via USB; motor return bonded at the Pico, single-point bond to chassis. No motor current in the USB cable shield. |
| BRD-01 connection | **None.** No `J123`, no `PICO_TX`/`PICO_RX`, no `PICO_STOP_N`, no `PICO_HEARTBEAT` level, no shared signal ground between BRD-01 and the follower. |

The Pico is powered from its own USB. BRD-01 supplies no power to the follower.

## 3. Information that must cross

| Direction | Content |
|---|---|
| PC → Pico | filtered **setpoint pose** (x, y, z, θ, φ), validity/status, setpoint **age**, commands (engage / home / stop), heartbeat |
| Pico → PC | state (idle / homing / tracking / stopped / fault), limit status, encoder position, fault code |
| Discrete | **None.** STOP is a message/setpoint plus the Pico's local watchdog, not a wire level. |

A stale or invalid setpoint is never actuated: see §4/§6.

## 4. Rates and limits

| Requirement | Value |
|---|---|
| Setpoint update | ≥100 Hz |
| Maximum setpoint age acted on | **50 ms** — older → local stop |
| State / encoder / fault report | ≥50 Hz |
| Heartbeat | PC→Pico at 100 Hz; absent for **100 ms** → local stop |
| Arm-motion stop response | ≤100 ms from stale setpoint, lost link/heartbeat, host request, limit or fault; end-to-end PC→Pico (#37) |
| End-to-end latency | filter-off ≤20 ms, filter-on ≤100 ms (2.133 ms acquisition + USB up + host filter + USB down + Pico; `contract/system_contract.md` SC-08) |
| Tracker independence | field, DDS/DAC and pose on BRD-01 continue through any arm stop (#30/#37) |

## 5. Free choices (implementers)

Encoding (binary, ASCII, JSON), field widths, byte order, CRC or checksum, CDC cadence above 100 Hz, acks/retries, the Pico state machine, homing sequence, acceleration profile, steps/mm, limit handling and how the Pico clamps out-of-range targets are implementer choices. The host filter algorithm is also an implementer choice provided it meets the ≥20 dB @6–12 Hz / ≤3 dB <1 Hz contract.

## 6. Failsafe

- The **Pico stops locally** when the setpoint is older than 50 ms, the heartbeat is absent for 100 ms, the USB link drops, a limit/fault is asserted, or the host requests a stop. STOP is a setpoint/message plus a watchdog, **not** a hardware level — the BRD-01 arm latch (`PICO_STOP_N`, `PICO_STOP_REQ_N`, `/power/ARM_Q`) and `J123` are deleted by the hardware stream under #37.
- There is **no panel E-stop on BRD-01**. The last hardware-independent stop path was removed by #30; with #37 there is no BRD-01 stop path at all — the arm stop depends on the host link, the PC software, the Pico USB and the Pico firmware. This is accepted explicitly.
- A genuine FPGA/ADC/driver fault is a separate tracker-side safe state: the DDS stops and all eight DAC channels go zero-scale (`icd/dac_fpga.md` §3). It does not itself move the arm; a host/PC fault or a stale setpoint causes the Pico local stop.
- An arm stop never removes the field: `+15V_FUSED` is unswitched and the pose stream continues (#30/#37).

## 7. Open items

1. The Pico side supplies the frame definition once chosen; the PC side freezes its encoder to it. Add the agreed vectors to `pico_link/vectors/`.
2. Measure end-to-end latency (§4) on the bench; the old FPGA-only ≈9.1 ms figure does not cover the USB→host→USB→Pico path.

## 8. Related

- `contract/system_contract.md` SC-08/SC-10 — end-to-end path and ownership.
- `contract/decisions_log.md` #30 (arm-only STOP scope) and #37 (this split).
- `docs/phase2/contract_change_architecture_draft.md` — change record.
- `docs/phase2/system_flowchart.md` — flow charts (Rev A historical, #37 note).
