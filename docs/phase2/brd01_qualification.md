# BRD-01 qualification record · 14 December 2026

**Hold for qualification.** Schematic 71fc1cb, BOM b77bf83, eight simultaneous 150 mA RMS tones. No matching instrument captures, calibrated pose records or thermal logs were available. No hardware was energized. This evaluates the requested 100 mm fallback volume under SC-01d. It does not amend the locked 150 mm design target or approve a power-tree deviation.

## 1. Current regulation — phase screen passes, accuracy and drift fail in the model

Using the [DDS estimates](../../hardware/brd-01/kicad/dds-operating-points.csv), the reduced loop gives 151.48–154.90 mA at nominal RLC with zero buffer output resistance. Keep zero default amplitude. No single scaling constant qualifies these commands.

The [screen](../../simulations/brd01_qualification.py) evaluates 36 combinations of 2.32/2.90/3.48 Ω, 63.2/79/94.8 µH, 11/22 µF and 0/5 Ω buffer output resistance. It includes the 1 Ω shunt, 10 MHz single-pole amplifiers, 15 kΩ into 250 kΩ parallel with 3.5 pF, sense gain, command divider, filter and DAC hold. The [LMH6321 electrical table](https://www.ti.com/lit/ds/symlink/lmh6321.pdf) lists 5 Ω at ±10 mA. This is a sensitivity case, not a bound at 212 mA peak.

- Descending outer-loop unity crossing 47.27–73.18 kHz and phase margin 78.67–94.97° against proposed 45°. No proof of local amplifier stability, clipping, full pole locations, cable, coupling or common-return behavior.
- Predicted 129.23–161.75 mA RMS across cases and tones. A 3.93% winding resistance increase over 10 °C produces 0.237–0.402% worst-tone amplitude change across cases, above DRV-03's proposed 0.1%. Other temperature effects excluded.
- Worst required DAC amplitude 2.186 V peak exceeds 2.15 V by 36 mV. At nominal RLC with 5 Ω buffer resistance, estimated U702 peak is 11.748 V, already equal to the low positive supply estimate before output swing losses. Check clipping before changing the divider. A larger DAC range alone cannot fix amplifier saturation.

**Close with** measured complex coil impedances and cables, loop injection and load steps for all channels, calibrated shunt gain, both polarities and all-tone operation at 18–28 °C. Capture clipping, drift, distortion, trip and fault-response latency. Evaluate per-tone amplitude correction using measured current if open-loop command calibration cannot hold tolerance. Keep 150 mA RMS as a ceiling. The positive comparator crossing near 253 mA peak is above 212 mA peak and cannot enforce that ceiling.

## 2. ADC supply sequence — insufficient modeled discharge reserve

[TLV809E timing](https://www.ti.com/lit/ds/symlink/tlv809e.pdf) specifies delay at 10% overdrive. The sensitivity case now allows time to 0.9 × 4.63 × 0.98 V, then 51 µs. With 2.4 µF and 72.69 Ω the time constant is 174.46 µs. At the [TS5A3159](https://www.ti.com/lit/ds/symlink/ts5a3159.pdf) 1.65 V operating floor, REF is 0.0051, 0.3373 and 1.3611 V at 2, 5 and 10 V/ms respectively. A ramp is different from the specified step. These are illustrative results.

The 0.3 V stored-charge screen assumes the rail could collapse immediately after that point. At 1.65 V the [AD7768-4](https://www.analog.com/media/en/technical-documentation/data-sheets/ad7768-ad7768-4.pdf) reference upper limit is 1.95 V. Missing this reserve alone does not show damage. The switch requires analog terminals within its rails for normal operation. If REF holds 4.10 V until the assumed switching time, +5VA could have dropped to 3.83 V at 5 V/ms or 3.57 V at 10 V/ms. The latter would exceed the ADC allowance before discharge. Real buffer dropout and diode conduction must be measured.

**Close with** simultaneous AVDD1, REF1+, REF2+, reset and switch voltage captures through turn-on, slow brownout, abrupt loss and rapid restart. Record maximum REF minus AVDD1 throughout, including after switch dropout. Require ≤0.30 V and verify switch port limits and ADC settling. If needed evaluate earlier supply-loss detection with hold-up on the ADC supply.

## 3. Thermal — plausible nominal estimate, no soak evidence

For one channel use V × (Ipeak/π + IQ) − Irms² × 3.9 Ω. With the 14.9 mA programmed-limit example from TI, expect 1.149 W per buffer or 9.19 W total at 15 V. The earlier 11 mA estimate gives 8.72 W. At 16.5 V and 20.5 mA the stress example gives 1.365 W each or 10.92 W total. Those IQ values use TI's 750 µA test point, not measured bias for this circuit. With 37.8 °C/W DDA reference-board thermal resistance and 28 °C ambient these examples give 71.4 and 79.6 °C junction estimates. Copper, adjacent devices and the enclosure can change them substantially. Nominal winding heat is 65.25 mW per coil.

**Close with** steady-state logs at the highest intended ambient, all eight channels enabled, converter, LDO, buffer top, coil and board temperatures and simultaneous current drift. Check the proposed FG-07 rise ≤20 °C and manufacturer junction limits with measurement uncertainty and application derating.

## 4. Protection and converter — nominal ratings supported, fault response open

[TRACO](https://www.tracopower.com/products/tmr6wi.pdf) specifies 9–36 V, 200 mA per ±15 V output and 1.6 A slow-blow input protection. F202 matches the recommendation. Screening loads of 60.70 and 58.75 mA use about 30% of each output and 1.79 W of 6 W. U203 pins 1 and 7 share ground. The provisional TMR8 mechanical assignment still needs physical fit verification before layout.

[D201 SMBJ18A](https://www.st.com/resource/en/datasheet/smbj18a.pdf) has 29.2 V and 39.3 V clamping specifications for different test pulses. The second exceeds the LMH6321 36 V absolute supply maximum. It is not a prediction of actual bus voltage with the input filter. D201 lies downstream of L203. Neither upstream stress nor fuse clearing can be inferred from its polarity or DC stand-off. The nominal 1.6 A branch and 3.15 A input ratings alone cannot establish selective clearing with a current-limited adapter.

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

The last command intentionally returns a failure while the 5 V/ms reserve is unproven. The other commands check consistency and calculate estimates only.
