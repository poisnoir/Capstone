# BRD-01 analog design review

> Historical revision. See the [150 mA design record](brd01_150mA.md) for current component values, wiring and qualification limits.

> **150 mA RMS revision, 2026-12-14.** The [current electrical design](brd01_150mA.md) supersedes earlier midpoint, SET, bypass, filter and operating-point values below. Critical changes remain proposals.

[Translate the original identifiers to the current schematic](../../hardware/brd-01/kicad/reference-map.csv).

This review uses the **original schematic references before reannotation**. Pin numbers are physical package pins. The checks compare KiCad XML connectivity with the manufacturer documents below. Calculations use ideal components and nominal rails. They do not certify assembled performance.

## Pen input repair

The original ERC reported no errors, despite a supply connection on the negative signal leg. A fresh XML export after repair shows the following changes. The project ERC also passed at this checkpoint.

| Pins | Before | After |
|---|---|---|
| C114.2 and R104.1 | +12VA, shared with C115.1 | Joined only to U104.4 |
| U104.4 | Ground, shared with C115.2 | PEN1 negative signal after the 10 µF coupling capacitor |
| R104.2 | Ground | Ground, providing a 10 kΩ bias return |
| C115.1 and C115.2 | +12VA and ground | Dedicated 100 nF bypass across the same rails |

Each signal now follows the same input topology on U104, U106 and U107. A 100 Ω series resistor feeds two rail clamps ahead of a 10 µF series capacitor. Each amplifier input has its own 10 kΩ return. The upper diode cathode goes to +12VA and the lower diode anode to −12VA. Verify leakage, surge current, capacitance including cable and connector, and common-mode rejection on both populated pens. The two 10 kΩ returns imply roughly 20 kΩ differential loading in band, well below the proposed 1 MΩ input goal. Check loaded coil gain, noise and resonance before accepting that compromise. [Nexperia BAS70H, Tables 2 and 6](https://assets.nexperia.com/documents/data-sheet/BAS70H.pdf) and [TI INA163, pp. 1–2, 6 and 8](https://www.ti.com/lit/ds/symlink/ina163.pdf).

INA163 pins 5/4 receive the positive/negative inputs. Pins 11/6 use ±12VA, pin 10 is grounded and pin 8 senses output 9. The 176 Ω resistor between 3 and 12 gives nominal gain 1 + 6000/176 = 35.09. The sensor stages use 499 Ω inputs and 1 kΩ feedback for 2.004 differential gain, or 70.32 overall at low frequency above the coupling corner. Ch0 uses 1 kΩ throughout for unity conversion. The 330 pF feedback capacitors give an ideal 482 kHz pole. Measure relative phase across all tones.

## Conversion and reference

- **U105 and U108.** For each ADA4940-2, pins 3/4/9/10 and active-low disable pins 14/20 are high at +5VA. Pins 15/16/21/22 and the exposed pad return to ground. Pins 17/11 use ADC VCM. Positive outputs 18/12 connect to 2/8, negative outputs 19/13 to 23/5. Feedback from each output returns to the opposite input polarity. Each ADC leg has 20 Ω series and 470 pF to ground, with 100 pF differential. Check stability, distortion and settling with precharge enabled. If Ch3 components are omitted, review U108's enabled second half for floating inputs and missing feedback before assembly. [ADA4940-2, Table 13 p. 10 and disable discussion p. 26](https://www.analog.com/media/en/technical-documentation/data-sheets/ada4940-1_4940-2.pdf) and [AD7768-4 Rev. D, Fig. 87 and Table 27 p. 59](https://www.analog.com/media/en/technical-documentation/data-sheets/ad7768-ad7768-4.pdf).
- **U101.** Pins 4/45/53/60 use +5VA, 35/57 use +3.3 V for I/O and SPI control. FORMAT0 low selects four lanes on 27 through 24. Leave 20, 22 and 23 open and pull DIN 21 low through R181. CMOS MCLK enters 32 through R100 (33 Ω), with 31 and 58 low. Pins 34/61/52 have 10/1/1 µF respectively. Pin 59 has 100 nF and requires Ch0 enabled. Verify the FPGA supplies a valid SYNC_IN on 36. START and SYNC_OUT are separate nets, so START alone cannot provide a physical loopback. Check 8.192 MHz DCLK, 256 kSPS and all four 32-bit frames after reset. [AD7768-4, Table 10 pp. 28–31, p. 60 and Table 34 p. 68](https://www.analog.com/media/en/technical-documentation/data-sheets/ad7768-ad7768-4.pdf).
- **U102 and U103.** ADR434 pin 2 takes +12VA, pin 4 is ground, 6 drives the OPA192 follower, and unused COMP 7 stays open. The follower senses before R186 (10 Ω), so a 1 mA average reference load would lose 10 mV at the ADC. REF1+ and REF2+ (6/43) share C101/C102 (10 µF and 100 nF) with 5/44 grounded. Confirm local decoupling at both pins in layout. Table 10 explicitly calls for 1 µF at REF1+. Shared aggregate capacitance alone does not establish local bypass performance. Measure droop, oscillation and settling. [ADR434 Rev. N, Figs. 2 and 47](https://www.analog.com/media/en/technical-documentation/data-sheets/adr430_431_433_434_435.pdf) and [OPAx192, p. 27 Fig. 62](https://www.ti.com/lit/ds/symlink/opa192.pdf).
- **D534 sequencing hold.** Anode 2 is on the ADC reference, cathode 1 on +5VA. The [BAS70H, p. 1](https://assets.nexperia.com/documents/data-sheet/BAS70H.pdf) permits 410 mV forward drop at 1 mA under its stated pulse conditions. That exceeds the [ADC's AVDD1 + 300 mV absolute limit, p. 23](https://www.analog.com/media/en/technical-documentation/data-sheets/ad7768-ad7768-4.pdf). The diode orientation is correct but compliance is unproven. Check startup, shutdown and lost +5VA with the reference still powered, including backfeed and diode current. Resolve any excess before release.

## Excitation and current feedback

**U10 DAC80508M.** RTE pins 1/6/7/16/17 are REF, ground, +5V_EXC, +3.3 V and grounded pad. Outputs 0–7 use 2–5 and 8–11. Pins 12–15 carry CS, SCLK, SDI and SDO. The M variant resets to midscale. C203 is 150 nF, exactly the recommended minimum before tolerance and bias. Check effective capacitance. At 3.3 V I/O, 49.152 MHz is within the 50 MHz write limit. Readback limits are 18 or 25 MHz depending on FSDO. Verify 10 ns SDI hold and CS gaps across all nine frames, including the software update at register 0x05 bit 4. [TI DAC80508, pp. 4–6, §8.3.2, Table 7 and §8.6.6](https://www.ti.com/lit/ds/symlink/dac80508.pdf).

**U80–U87 LTC1563-2.** Pin 1 high selects high speed, 9 low enables filtering. Pin 16 uses +5V_EXC and pin 8 is grounded. AGND 7 is bypassed with 100 nF. Pins 3/5/10/12/14 are grounded per manufacturer guidance. Each section has three equal resistors around summing pins 2 and 11. Six 42.7 kΩ parts per channel give 256 kHz × 10/42.7 = 59.95 kHz nominal. Check passband phase and first-image rejection. [LTC1563-2, pp. 8–10](https://www.analog.com/media/en/technical-documentation/data-sheets/156323fa.pdf).

**Current loop.** The [OPA192 DBV and OPA2192 D pinouts, §5](https://www.ti.com/lit/ds/symlink/opa192.pdf) give OUT/V−/IN+/IN−/V+ on 1–5 for U30–U39 and A output/−/+ on 1/2/3, B output/−/+ on 7/6/5, supply −/+ on 4/8 for U40–U43. Equal 10 kΩ networks subtract VMID from each return. U38 sums the eight outputs through 10 kΩ inputs and 20 kΩ feedback, giving −2 times the sum. Verify current amplitude, phase, saturation and loop stability with measured coil impedance. The output capacitors are 22 µF X7R on all eight channels, compared with the 100 µF architecture baseline. Reconcile this difference and measure effective capacitance under bias.

**Loaded midpoint hold.** U39 buffers the R380/R381 divider for BUFFER_VMID. The separate VMID_7V5 return uses R382/R383 (10 kΩ each) and C282/C283. At DC, ignoring leakage and offsets, each 1 Ω shunt feeds a 20 kΩ path to ground. Each negative-input resistor also draws approximately VMID/20 kΩ because the amplifier summing inputs sit near VMID/2. Eight channels thus add about 1.25 kΩ to ground. The resulting estimate is 15 V / (2 + 8) ≈ **1.50 V**. The unloaded divider value of 7.5 V cannot be assumed. Measure both nodes, startup transients, output-capacitor bias and shared-return ripple. Resolve the intended DC operating point before layout.

## Fault threshold and polarity

R710/R711 set TRIP_REF to 3.3 × 10/62.3 = 0.529695 V. The R720–R735 pairs add offset at each comparator's negative input. The 10 kΩ leg sees I_SENSE and the 100 kΩ leg sees +3.3 V. At equality,

    (10 × V_sense + 3.3 V) / 11 = V_trip_ref
    V_sense = 1.1 × 0.529695 V − 0.33 V = 0.252665 V

With unity sense gain and a 1 Ω shunt, **252.7 mA positive peak** is the ideal crossing. The 530 mV divider reading and 253 mA note agree. No divider change is justified by this calculation.

U60–U67 pin 3 receives the threshold, 4 the offset sense signal, 5/2 the 3.3 V supply and ground. Output 1 goes low on positive overcurrent. U600–U603 buffer push-pull outputs through open-drain channels 1→6 and 3→4, with 5/2 supply and ground. R712 pulls the common active-low line up through 4.7 kΩ. This detects positive peaks only and provides no hardware memory. Check negative excursions, comparator offsets and hysteresis, rail tolerance, pulse width and FPGA capture. [TLV3201, §5 and §§6.5–6.7](https://www.ti.com/lit/ds/symlink/tlv3201.pdf) and [SN74LVC2G07, §§4 and 7.2](https://www.ti.com/lit/ds/symlink/sn74lvc2g07.pdf).

U20–U27 use +15V_FUSED on pin 7, ground on 4 and the pad, buffered midpoint on 5, input/output on 3/6 and CL on 2. EF 1 is open. Relative to pin 5, the nominal programming voltage is 7.5 V, giving 400 × 7.5 V / 10.7 kΩ ≈ **280.4 mA**. This is a separate current limit. The nominal 27.7 mA gap does not guarantee ordering over tolerances. Verify both polarities, trip before limiting, sustained heating, and fault recovery starting with one channel at 150 mA. [LMH6321, Fig. 3-1, Eqs. 3–5 pp. 17–18 and Fig. 6-6 p. 22](https://www.ti.com/lit/ds/symlink/lmh6321.pdf).
