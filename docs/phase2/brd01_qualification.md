# BRD-01 qualification record · 14 December 2026

**Prototype routing review.** See the [routing handoff](../../hardware/brd-01/kicad/routing.md). The model uses eight simultaneous 150 mA RMS tones. No matching instrument captures, calibrated pose records or thermal logs were available. No hardware was energized. This evaluates the requested 100 mm fallback volume under SC-01d. It does not amend the locked 150 mm design target or approve a power-tree deviation.

## 1. Current regulation — modeled headroom passes, measured calibration required

The [screen](../../simulations/brd01_qualification.py) evaluates 36 combinations of 2.32/2.90/3.48 Ω, 63.2/79/94.8 µH, 11/22 µF and 0/5 Ω buffer output resistance. It includes the parallel shunt pair, 6.8 kΩ sense input, 10 MHz single-pole amplifiers, 15 kΩ into 250 kΩ parallel with 3.5 pF, command divider, filter and DAC hold. The [LMH6321 table](https://www.ti.com/lit/ds/symlink/lmh6321.pdf) specifies 5 Ω at ±10 mA. This sensitivity case does not bound performance at 212 mA peak.

- Descending outer-loop crossover 68.24–99.60 kHz and phase margin 65.00–80.84° against the proposed 45°. The ideal midpoint model excludes cable, coupling, local amplifier stability and nonlinear behavior.
- Maximum required DAC amplitude 1.931 V peak vs 2.15 V available. Estimated PI stage upper peak 13.253 V including a hot winding, 16.5 V buffer supply and exact half-supply midpoint. The assumed regulated +14.25 V stress corner leaves 0.997 V before swing losses. Confirm buffer and [OPA192](https://www.ti.com/lit/ds/symlink/opa192.pdf) clipping separately.
- The ideal [DDS estimates](../../hardware/brd-01/kicad/dds-operating-points.csv) give 135.61–159.87 mA RMS under the more detailed model. A 3.93% increase in coil resistance alone moves the worst tone by 0.178–0.294%, beyond the proposed 0.1% drift target. Do not apply the estimate column directly.
- Ratio correction with an ideal per-tone RMS reading, a nominal 149.925 mA target and integer DAC codes gives 149.922–149.928 mA when recalibrated at each condition. This checks quantization only. There is no claim of implemented RTL, measurement accuracy or convergence with real signals. Validate shunt tolerance, transfer gain and offset, noise, clipping, startup ramp, invalid-data response and thermal drift.

**Close with** measured complex coil impedances and cables, loop injection and load steps for all channels, calibrated shunt gain, both polarities and all-tone operation at 18–28 °C. Capture clipping, drift, distortion, trip and fault-response latency. Evaluate per-tone amplitude correction using measured current if open-loop command calibration cannot hold tolerance. Keep 150 mA RMS as a ceiling. The positive comparator crossing near 253 mA peak is above 212 mA peak and cannot enforce that ceiling.

## 2. ADC supply sequence — 5 V/ms screen passes, faster loss remains open

[TLV809E timing](https://www.ti.com/lit/ds/symlink/tlv809e.pdf) specifies delay at 10% overdrive. The sensitivity case now allows time to 0.9 × 4.63 × 0.98 V, then 51 µs. With 2.4 µF and 25.22 Ω the time constant is 60.53 µs. At the [TS5A3159](https://www.ti.com/lit/ds/symlink/ts5a3159.pdf) 1.65 V operating floor, REF is below 0.0001 V, 0.0031 V and 0.1708 V at 2, 5 and 10 V/ms respectively. A ramp is different from the specified step. These are illustrative results.

The 0.3 V stored-charge screen assumes the rail could collapse immediately after that point. At 1.65 V the [AD7768-4](https://www.analog.com/media/en/technical-documentation/data-sheets/ad7768-ad7768-4.pdf) reference upper limit is 1.95 V. A residual below 0.3 V alone does not prove correct sequencing. The switch requires analog terminals within its rails for normal operation. If REF holds 4.10 V until the assumed switching time, +5VA could have dropped to 3.83 V at 5 V/ms or 3.57 V at 10 V/ms. The latter would exceed the ADC allowance before discharge. Real buffer dropout and diode conduction must be measured.

**Close with** simultaneous AVDD1, REF1+, REF2+, reset and switch voltage captures through turn-on, slow brownout, abrupt loss and rapid restart. Record maximum REF minus AVDD1 throughout, including after switch dropout. Require ≤0.30 V and verify switch port limits and ADC settling. If needed evaluate earlier supply-loss detection with hold-up on the ADC supply.

## 3. Thermal — plausible nominal estimate, no soak evidence

For one channel use V × (Ipeak/π + IQ) − Irms² × 3.9 Ω. With the 14.9 mA programmed-limit example from TI, expect 1.149 W per buffer or 9.19 W total at 15 V. The earlier 11 mA estimate gives 8.72 W. At 16.5 V and 20.5 mA the stress example gives 1.365 W each or 10.92 W total. Those IQ values use TI's 750 µA test point, not measured bias for this circuit. With 37.8 °C/W DDA reference-board thermal resistance and 28 °C ambient these examples give 71.4 and 79.6 °C junction estimates. Copper, adjacent devices and the enclosure can change them substantially. Nominal winding heat is 65.25 mW per coil.

**Close with** steady-state logs at the highest intended ambient, all eight channels enabled, converter, LDO, buffer top, coil and board temperatures and simultaneous current drift. Check the proposed FG-07 rise ≤20 °C and manufacturer junction limits with measurement uncertainty and application derating.

## 4. Protection and converter — nominal ratings supported, fault response open

[TRACO](https://www.tracopower.com/products/tmr6wi.pdf) specifies 9–36 V, 200 mA per ±15 V output and 1.6 A slow-blow input protection. F202 matches the recommendation. Screening loads of 58.70 and 58.75 mA use about 30% of each output and 1.76 W of 6 W. U203 pins 1 and 7 share ground. The TMR6-specific footprint follows TRACO page 4. Verify fit against a sample before fabrication.

[D201 SMBJ18A](https://www.st.com/resource/en/datasheet/smbj18a.pdf) has 29.2 V and 39.3 V clamping specifications for different test pulses. The second exceeds the LMH6321 36 V absolute supply maximum. It is not a prediction of actual bus voltage with the input filter. D201 lies downstream of L203. Neither upstream stress nor fuse clearing can be inferred from its polarity or DC stand-off. The nominal 1.6 A branch and 3.15 A input ratings alone cannot establish selective clearing with a current-limited adapter.

The prototype DC entry uses the designated center-positive ME60A1503F01. The removed Q201 stage leaves the board without reverse-polarity protection. Include verification of the actual adapter polarity in the bring-up procedure. [Power-entry design record](brd01_150mA.md#power-entry-simplification-2026-12-14)

### F202 removal assessment

**Keep F202 for this prototype.** The KiCad netlist shows that F202 pin 2 connects only to U203 +VIN pin 2. U203 was selected for its bipolar outputs. TRACO's automatic short-circuit recovery is an output specification. The datasheet recommends a 1.6 A time-delay input fuse and leaves the external fuse decision to the application. It gives no safe energy or upstream fuse limit for an internal input-stage fault. [Pin register](../../hardware/brd-01/kicad/pin-register.csv) · [TRACO datasheet, p. 2](https://www.tracopower.com/tmr6wi-datasheet#page=2)

The ME60A1503F01 is rated 15 V at 4 A continuously. Its overload protection is specified at 130–180% of rating, equivalent to 5.2–7.2 A at nominal output voltage. Short-circuit protection uses automatic retry. The datasheet gives no peak current, on-time or retry period for the short-circuit waveform. Schurter's 3.15 A F201 cartridge has a minimum pre-arcing time of 60 minutes at 1.5× rated current (4.725 A) under the datasheet test conditions. Its next specified point is 30 minutes maximum pre-arcing at 2.1× (6.615 A) with continuous current. Bourns gives F202 a maximum clearing time of 5 seconds at 2.5× rated current (4.0 A) at 25 °C. Its published maximum does not cover the lower branch currents below. [ME60 electrical specifications](https://www.advancedenergy.com/getmedia/690b915d-508e-4389-a758-42b6474df4c8/ENG-ME60-01-12-27-24.pdf#page=2) · [ME60 output ratings](https://www.advancedenergy.com/getmedia/690b915d-508e-4389-a758-42b6474df4c8/ENG-ME60-01-12-27-24.pdf#page=5) · [Schurter fuse ratings](https://www.schurter.com/en/datasheet/typ_spt_5x20.pdf#page=3) · [Bourns fuse ratings](https://www.bourns.com/docs/product-datasheets/sf-1206sa-w.pdf#page=1)

Run `ngspice -b simulations/brd01_f202_dc.cir` from the repository root. The [screening model](../../simulations/brd01_f202_dc.cir) uses an ideal 15 V bus, 0.5 A of assumed other board load and three equivalent resistances from U203 +VIN to ground with F202 bypassed. It neglects wiring and fuse voltage drops. Fault power is dissipation in the modeled resistance. Where the fault physically occurs determines where that power is dissipated.

| Equivalent fault resistance | U203 branch current | F201 current | Fault power |
|---|---:|---:|---:|
| 6.00 Ω | 2.50 A | 3.00 A | 37.5 W |
| 5.00 Ω | 3.00 A | 3.50 A | 45.0 W |
| 4.29 Ω | 3.50 A | 4.00 A | 52.5 W |

A 6 Ω input-side fault can draw 2.5 A through the converter branch with both the adapter and F201 still within their rated currents. The cases illustrate the range of current the adapter can sustain without entering overload. They do not establish how a failed converter behaves or when either fuse would open. C202 alone stores 0.113 J at 15 V from ½CV². It is on the F202 input side and downstream of F201, so a downstream input short can take its initial discharge current through the branch without that current passing through F201. The 0.113 J excludes the other bus capacitors and adapter energy. [C202 manufacturer data](https://industrial.panasonic.com/ww/products/pt/aluminum-cap-lead/models/EEUFR1V102)

To qualify a bypass, obtain the applicable input-fault conditions from TRACO or address the credible internal fault modes in a controlled single-fault assessment. The current PCB has no routed branch geometry for a thermal calculation. Verify that the routed supply and return, including pads and vias, tolerate the sustained fault current and the measured adapter and capacitor discharge waveforms. Measure cold start, hot restart, representative partial faults and hard shorts with the designated adapter. Include both F202 configurations for the comparison. Check temperature and damage limits for the branch and adjacent materials under sustained faults and retry. Count F202 clearing only over the conditions where measured or specified timing supports it. A deliberate output short checks U203's output recovery function and gives no evidence about an internal input fault.

**Close with** defined adapter/cable fault envelope, time-current and energy coordination, current-limited startup and load transitions, both sides of the input network, rail overshoot, ripple, asymmetric loads and recovery captures. Check converter and analog outputs against component operating limits. Obtain the required power-tree change record before release under hardware/AGENTS.md.

## 5. Tracking and field — sampled geometry passes, physical accuracy and exposure open

The original [OSF Rev C archive](https://api.osf.io/v2/files/5823194c594d90004d6dabfd/) matched the published SHA-256. The script follows D14 winding centerlines through both vias and the 1.6 mm layer separation. All top layers assumed coplanar. No connector leads, mounting offsets, nearby metal, harmonics or sensor-core distortion. Jaeger (3.17–18) gives vector fields. SC-04a uses the sum of RMS vector magnitudes. This is a project check, not an exposure certificate.

- 7³ locations spanning ±50 mm in x/y and 85.6–185.6 mm in z, 25 pitch/yaw combinations each spanning ±45°. All 8,575 sampled physical Jacobians had rank five using orthogonal tangent axes at the sensor normal. This avoids the polar coordinate singularity.
- At the 95th percentile, independent equal per-tone RMS noise must be about ≤114 pT for 0.15 mm and ≤100 pT for 0.1° in this local ideal estimator bound. The angular metric is physical tilt, not separate Euler-coordinate errors. Retain the contract gates. No measured noise or actual solver accuracy follows from a lower bound.
- Maximum sampled sum in the cube 8.886 µT. On 300 × 300 mm planes with 5 mm spacing the maxima were 15.985 µT at 57 mm, 8.886 µT at 85.6 mm and 3.288 µT at 152 mm. Side, underside and closer accessible points remain unverified.

**Close with** guard and metal-clearance inspection, calibrated multi-tone field-probe scan of every accessible surface against SC-04a/b, measured noise and per-coil calibration. Record independent ground-truth residuals on both 7 × 7 planes and at the far face and extreme orientations. Verify ≤2 mm / 1°, jitter, pose rate and latency with all tones active.

## Reproduction

From the repo root, save the OSF archive as `reference-cache/Anser-RevC.zip` (local only). Use Python with NumPy for the trace model, KiCad CLI and ngspice for circuit checks.

```sh
python3 tools/check_brd01.py
python3 tools/check_brd01_analog.py
python3 simulations/brd01_qualification.py
python3 tools/check_brd01_analog.py --strict
```

The strict check covers the 5 V/ms ADC limit and discharge reserve. It reports 10 V/ms separately as an open case. Run `python3 tools/check_brd01_routing.py` for ERC and pad checks. None of these commands verifies physical hardware.
