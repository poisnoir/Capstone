# BRD-01 — one-board electronics

The 2026-10-28 decision (`contract/decisions_log.md` #25) puts the whole
electronics chain on one 6-layer board (layer count amended 2026-11-28, #36). Zones:

| Zone | Contents | Contract |
|---|---|---|
| Power entry / arm STOP | 15 V adapter input restricted to the designated verified center-positive ME60A1503F01 adapter, fuse/TVS, no reverse-polarity protection, arm STOP latch (no relay), DC-DC, LDOs | #7, #10, #31 (supersedes #20 part list), #25 |
| FPGA + clock | XC7A35T-1FTG256C, QSPI, 32.768 MHz XO, USB-UART | #21, #26, SC-07 |
| Excitation | DAC80508, 8× LTC1563-2, 8 current loops, current sense | #19, SC-03 |
| Receiver | INA163 + ADA4940-2 + AD7768-4, reference, RC input network | #5, #17, SC-05 |
| Connectors | FG-01, pen and host USB only; BRD-01 is independent of the manipulator (#37); `contract/icd/pico_link.md` now describes the PC↔Pico link (owned by the contract stream) | SC-05b, `contract/icd/pico_link.md` |

Subfolders:

- [KiCad project and BOM-to-CAD mapping](kicad/README.md) — five populated draft sheets, release holds and verified library mappings.
- `driver/` — vendor AC current-driver reference (Rev_A) + new driver work.
- `frontend/` — vendor sensor-amplifier reference (Eagle E301) + new receiver.

Design record: `docs/phase2/system_schematic.md` (zones, pin assignment),
`docs/phase2/driver_power_requirements.md`,
`docs/phase2/frontend_requirements.md`,
`docs/phase2/adc_interface_closure.md`.

Open before layout: the BOM-to-CAD release checks, 35T→50T pin compatibility,
HR-bank coverage, shield-can footprint, connector placement and thermal path.
There is no E-stop relay to select (K1/K2 were removed; arm STOP is a latch). Schematic rev 0.1 is fully captured with zero ERC
violations; it is not frozen until the decisions-log part checks are closed.
