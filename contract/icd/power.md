# ICD — Power, rails and grounding

**Status:** stub, not frozen. **Owner:** Tung. **Canonical sources:**
`contract/decisions_log.md` #7, #10, #11, #20, #25, #30, #31, #37;
`docs/phase2/power_tree_v2.md`; `docs/phase2/system_schematic.md` §2.
The arm-only STOP scope follows #30; its transport follows **#37 (2026-11-29)**:
BRD-01 has no arm connection, so the former hardware latch is deleted, not
replaced. The rail list follows **decision #31, power tree v2 adopted
2026-11-25** (#20's part list is superseded; its adapter and one-board intent
stand).

This stub does not add requirements. Until frozen, the decisions log and the
schematic are authoritative.

## What is already fixed

- One external medical-grade 15 V / 60 W adapter (ME60A1503F01); no on-board
  mains stage.

| Rail | Source | Load | Notes |
|---|---|---|---|
| `+15V_FUSED` | ME60A1503F01 via F1/TVS/L1 | 8× LMH6321 driver rail, U147, U5 | unswitched; no E-stop contact in the field path (#30) |
| `+6V` | U147 TPSM63604, 6.0 V at 1.024 MHz synced to `BUCK_SYNC` | U144/U145/U7, U149/U146 via FL1/FL2 | `PG_6V` starts the downstream sequence |
| `+1V0_FPGA` | U144 TPS62130A | FPGA VCCINT/VCCBRAM | EN ← `PG_6V` |
| `+1V8_FPGA` | U145 TPS62130A | FPGA VCCAUX | EN ← `PG_1V0` |
| `+3.3V` | U7 TPS62130A | FPGA VCCO, AD7768 IOVDD, FT231X, logic | EN ← `PG_1V8` |
| `+5V_EXC` | U149 TPS7A4701 | DAC80508, 8× LTC1563-2 | excitation rail |
| `+5VA` | U146 TPS7A4701 | AD7768-4, 2× ADA4940-2 | receiver rail; `D_REF` clamps ADC_REF |
| `±12VA` | U5 MGJ2D151515SC → U6 LT3045-1 / U2 LT3093 | INA163, OPA192, ADR434 buffer | isolated analog |

- Removed by #31: OKI-78SR-5 (`+5V`), RV-1515D and TPS7A20 / TPS7A2033. The
  captured BRD-01 schematic already implements these rails; BOM reconciliation
  is tracked separately. #31 closes the former contract-vs-board part conflict.
- One box with an internal shield partition. There is **no panel E-stop, K1 or
  K2** on BRD-01; `+15V_FUSED` feeds the eight LMH6321 continuously and an arm
  STOP never removes the field (#30).
- **No arm connection on BRD-01 (#37, 2026-11-29).** `J123`, `PICO_STOP_N`,
  `PICO_STOP_REQ_N`, `/power/ARM_Q` and the whole arm-stop latch (`U751`–`U755`,
  `SW750`, `R750`–`R754`, `C755`) are **deleted**, not replaced; `U4.P4` is freed.
  The arm stop is now PC→Pico over the Pico's own USB CDC (`icd/pico_link.md`
  Rev C): the Pico stops locally on a stale setpoint (>50 ms) or a missing
  heartbeat (100 ms), ≤100 ms end-to-end, while field, DDS/DAC and pose on
  BRD-01 continue. The former hardware-independent stop path (#30) is gone —
  accepted explicitly. **There is no replacement hardware stop on BRD-01.**
- A genuine FPGA/ADC/driver fault still reaches `/DRIVER_FAULT_N` at `U4.R1`
  and stops the DDS (zero-scale + one TRIGGER, `icd/dac_fpga.md` §3). This
  tracker-side safe state is separate from the arm stop and does not depend on
  the deleted latch.
- Programmable current setpoint 150–500 mA; prototype at 150 mA first; 250 mA
  fallback with rail/series-cap/heatsink changes.

## Open

- Exact connector, fuse, TVS and inrush protection part numbers.
- Chassis bonding point and single-point ground.
- Shield-can footprint and partitioning on BRD-01.
- Thermal soak and EMI test plan; TPSM63604 1.024 MHz sync lock on the bench;
  MGJ2 45 kHz spur and load margin; FPGA current vs Power Estimator.
- `TRIP_REF` divider (R710/R711 ≈ 0.53 V) vs the two driver-sheet trip notes
  (~253 mA, ~280 mA): measure before changing any resistor (power_tree_v2 §7).
- `D_REF` forward drop at the fault current: clamp is compliant only while
  Vf ≤ 0.3 V (power_tree_v2 §7 C7).

## Change control

Any change to the fixed rail list is a contract change: `contract-change` issue →
PR → two approvals → VERSION + CHANGELOG → tag.
