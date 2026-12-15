# BRD-01 schematic review

> Historical revision. See the [150 mA design record](brd01_150mA.md) for current component values, wiring and qualification limits.

> **150 mA RMS revision, 2026-12-14.** The [current electrical design](brd01_150mA.md) supersedes earlier midpoint, SET, bypass, filter and operating-point values below. Critical changes remain proposals.

> **Power-entry update, 2026-12-14.** Q201, D202 and R202 are removed; see [Input protection and adapter restriction](brd01_150mA.md#power-entry-simplification-2026-12-14) and the [routing handoff](../../hardware/brd-01/kicad/routing.md).

**Engineering draft. Hold fabrication and unrestricted power-up.** Use the [pin register](../../hardware/brd-01/kicad/pin-register.csv) for connectivity. The [annotation map](../../hardware/brd-01/kicad/reference-map.csv) translates the original numbers in the power and analog reviews, earlier reports and interface contract. The hundreds portion identifies the KiCad hierarchy page, including pages 7–14 for the eight instances of the same driver channel. PDF print order can differ.

## What changed

- [Receiver and driver review](brd01_analog_audit.md) records the PEN1 repair. C425.2 and R413.1 previously went to +12VA while U404.4 went to ground. These three pins now form the negative signal input. C426 remains a separate supply bypass.
- [USB and FPGA review](brd01_digital_audit.md) traces both USB-C orientations. D601.2 now protects USB_DM at J612.A7/B7 and R501.1. D601.3 stays grounded.
- [Power review](brd01_power_audit.md) gives manufacturer sections, assumptions and corner calculations. The 1.0, 1.8 and 3.3 V stages now use 4.99, 24.9 and 61.9 kΩ upper resistors respectively, each over 20 kΩ, all 0.1%. This retains the ratios and reduces leakage sensitivity tenfold.
- Each hierarchical signal has one port per child sheet and a matching parent pin. The connector page retains physical connector symbols. Rails including +6V use power symbols. GND uses ground symbols. CMC_POS stays local to the input filter.

## Review questions and photo

**Power sequencing.** The 100 kΩ PG pull-ups connect to +6V. PG sequences enables locally and never enters U503. All three DEF inputs stay low. The handwritten 2.5 MHz ground suggestion fits U209 and U206. U208 deliberately uses PG_1V0 to select the lower frequency after startup for 1 V minimum on-time margin. Verify the transition under load. BUCK_SYNC on U503.R3 is a separate optional clock for U207. Keep it inactive during startup. See the [TPS62130A datasheet](https://www.ti.com/lit/ds/symlink/tps62130a.pdf) and the power review for timing.

**5 V programming.** Grounding the 0.4 V and 3.2 V options adds to the 1.4 V base. Adding the handwritten 0.2 V option as well would produce 5.2 V. Retain the TPS7A47 stages. A 7805 substitution from a nominal 6 V feed lacks a demonstrated dropout budget. Verify input capacitance, worst-case input voltage and output noise at load.

**Grounds and battery.** Use one continuous GND net on the reference planes. Route high-current switching loops away from the receiver and keep CHASSIS distinct. U203 ties input return and output common together. It supplies bipolar rails without system isolation or any medical isolation claim. Check ripple at the amplifier and in the sampled spectrum. Keep the pen passive. A battery on the board would still need bipolar conversion and would share return paths through the ADC and USB. Compare alternatives on measured in-band noise, run time, startup and cost before changing the agreed architecture.

**TVS and reverse polarity.** The prototype omits Q201, D202 and R202 and uses the designated center-positive adapter. D201 remains across the filtered 15 V rail. Its 39.3 V clamp rating for the specified short test pulse exceeds the LMH6321’s 36 V absolute supply limit. Verify the actual rail waveform and fuse coordination before release. The current TMR 6-2423WI has a 9–36 V operating input range. The older 16.5 V input limit in the power audit refers to the previous converter. [Current protection assessment](brd01_qualification.md#4-protection-and-converter--nominal-ratings-supported-fault-response-open) · [TRACO converter datasheet](https://www.tracopower.com/products/tmr6wi.pdf)

**Capture and demodulation.** The eight fields share the receiver in frequency. Each 512-sample block at 256 kSPS spans 2 ms. FPGA Goertzel processing extracts the eight tone components directly from those time samples. Spatial position comes from fitting the measured components to the field model afterward. See [SC-03 and SC-08](../../contract/system_contract.md).

**Current limits.** The project uses 150 mA RMS per coil, 212 mA peak. The [current workbook](../../hardware/bom/BRD-01_Power_and_Current_Budget.xlsx) estimates 27 W or 1.8 A at 15 V. U203 and the ADC reference sequence remain open. The revised loaded return simulates at 7.496 V. See the [150 mA calculations and critical change proposals](brd01_150mA.md).

## Reproduction and open items

Run from the repository root with KiCad 10 installed.

```sh
python3 tools/test_kicad_wire.py
python3 tools/check_brd01.py --register hardware/brd-01/kicad/pin-register.csv
kicad-cli sch erc --exit-code-violations -o /tmp/brd01.erc hardware/brd-01/kicad/brd-01.kicad_sch
kicad-cli pcb drc --schematic-parity -o /tmp/brd01.drc hardware/brd-01/kicad/brd-01.kicad_pcb
```

Use the optional `--baseline` argument with an XML netlist exported from b7e2428 to check the migration. See the [wiring tool guide](../../tools/kicad_wire.md). The [source index](../reference/brd01-sources.csv) lists local-only documents by checksum and includes two candidate devices. Generic passive selection and full visual clearance review remain open.

The [PCB mapping](../../hardware/brd-01/kicad/pcb-reference-review.csv) records a prior review. This electrical phase excludes PCB updates.
