# Plan: Phase 2 report §5.3 "ADC Anti-Aliasing Filter"

**Updated:** 2026-11-29. **Status:** drafted, cut for page length, in
`docs/phase2/report_section_5_3.md`. O1 resolved: the INA163 is ≈1.5 MHz at
G = 35 (datasheet curve). Its 1.3° lag is fixed and calibrated out; the
INA163 stays for its noise (owner decision). D2 is still open.
**Source state:** KiCad `hw/brd01-root-signals` at `3d5c3fb` (D1 caps) on top of
`1a4f4dc` (Ch0 feedback fix).

**Method reference (course document):** B. C. Baker, "Designing an anti-aliasing
filter for ADCs in the frequency domain," *TI Analog Applications Journal*,
2Q 2015, SLYT626 (`docs/reference/Antialiacing_filters_slyt626.pdf`, REF-15).
**Supporting:** AD7768-4 datasheet Rev. D (REF-07/REF-14), INA163 datasheet
(REF-16), ADA4940-2 datasheet (REF-14).

§5.2 left the filter maths to this section. §5.3 follows Baker's method and
applies it to our chain, showing at each step where a sigma-delta converter
changes the answer.

## 1. Structure: Baker's six frequencies, applied in order

Baker places six frequencies on one axis (his Fig. 2) and designs left to right:
fSIGNAL → fLSB → fC → fPEAK → fS → fGBW. The section uses the same order, with
one subsection or paragraph per frequency. Figure 5.3a is our own version of his
Fig. 2.

The analog chain under study, for one channel: pen coil → 100 Ω / 10 µF input
network → INA163 (G = 35) → ADA4940-2 (G = 2, 1 kΩ ∥ 330 pF feedback) →
20 Ω / 470 pF / 100 pF RC → AD7768-4 (fMOD 8.192 MHz, wideband filter,
ODR 256 kSPS).

### 1.1 fSIGNAL: input signal bandwidth

- The eight tones run from 20 to 34 kHz, so **fSIGNAL = 34 kHz**. Baker's
  example uses 1 kHz.
- Unlike his DAQ example, we only care about eight known frequencies. Gain and
  phase must stay stable at those points; they need not be flat across a band.

### 1.2 fLSB: tolerated gain error

- Baker's test: 20·log[(2^N − err)/2^N]. That is −2.12 mdB for 1 LSB at 12 bits.
- Our numbers:
  - The total analog droop at 34 kHz is **−0.026 dB**: −0.0215 dB from the
    482 kHz pole, −0.0041 dB from the INA163 and ≈0 from the RC. That is
    ≈200 LSB at 16 bits.
  - The single pole alone holds 0.005 dB (the AD7768-4's own passband ripple)
    only up to 16.4 kHz, so **fLSB < fSIGNAL by Baker's literal test**.
- Why that is acceptable, and where we depart from Baker:
  - The droop is a fixed gain at eight fixed frequencies. The per-coil
    calibration scalar κ (SC-02; Jaeger §7.2.2) absorbs it, as it absorbs coil
    and amplifier gain.
  - What κ cannot absorb is *change* after calibration. So we apply fLSB to the
    variation: a 1 % shift in the pole moves the 34 kHz gain by **0.00044 dB**,
    ≈3 LSB at 16 bits.
  - This is the "LSB" criterion we design to: drift and channel mismatch, not
    absolute flatness.
- Phase gets the same treatment, because the demodulator needs ±0.1° between
  channels (`adc_justification.md` §8):
  - The pole adds 4.0° at 34 kHz. A 1 % component tolerance changes that by
    0.04°.

### 1.3 fC: filter corner

- Baker's rule for a 4th-order filter: fC ≈ 10 × f1LSB. His 10 kHz corner sits
  10× above a 1 kHz signal.
- Ours is first-order: **fC = 1 / (2π · 1 kΩ · 330 pF) = 482 kHz ≈ 14 ×
  fSIGNAL**. It is set by the AD7768-4 datasheet's anti-saturation corner,
  fMOD/16 = 512 kHz (Rev. D p. 66), not by in-band error.
- **Topology departs from Baker.** He uses a 4th-order MFB Butterworth because a
  SAR has no digital filter. We use one pole: a capacitor across each
  ADA4940-2 feedback resistor. Reasons:
  - **Phase match.** Every extra analog pole adds mismatch near the band.
    `adc_justification.md` §9a: a 2nd-order section near 100 kHz costs
    0.3–0.5° per 1 % mismatch.
  - **The sharp filter is digital.** The AD7768-4 wideband filter is flat to
    0.4 × ODR = 102.4 kHz (±0.005 dB) and 105 dB down from 127.7 kHz. It is
    bit-identical across channels.
- **The RC network at the ADC input is not the anti-aliasing filter.** It is
  the charge-kickback reservoir: differential corner 11.9 MHz, −1.7 dB at fMOD.

### 1.4 fPEAK: amplifier full-scale output vs frequency

Baker: fPEAK = SR / (Vpp · π).

| Amplifier | Slew rate | Vpp at ADC full scale | fPEAK | vs fSIGNAL |
|---|---|---|---|---|
| INA163 | 15 V/µs | 4.10 V (half the ADC's 8.19 V diff span, before ×2) | **1.17 MHz** | 34× |
| ADA4940-2 | 95 V/µs | 8.19 V diff | **3.69 MHz** | 108× |

At the strongest real tone (3.40 V diff at the ADC), the INA163's fPEAK is
1.40 MHz. Both amplifiers deliver full swing well past 34 kHz. As Baker notes,
the slew-rate figure is a conservative estimate.

### 1.5 fS: sampling frequency and the Nyquist check

This is where a sigma-delta differs most from Baker's SAR, and the main
technical content of the section.

- **Two "sampling rates".**
  - The modulator samples at **fMOD = 8.192 MHz**, 241 × fSIGNAL, against
    Baker's 100× (100 kHz for 1 kHz).
  - The output rate is **ODR = 256 kSPS**. Its Nyquist frequency, 128 kHz, is
    handled digitally (105 dB).
- **Baker's Nyquist check, for our case.** He shows ≈50 dB of filter
  attenuation at fS/2. For a sigma-delta, the bands that fold back unattenuated
  are around the *modulator* rate (datasheet p. 65). Analog attenuation there
  (482 kHz pole + INA163 ≈1.1 MHz + RC):

| Frequency | Why it matters | Analog attenuation | Plus ADC | Total |
|---|---|---|---|---|
| 127.7 kHz (ODR/2) | Decimation Nyquist | −0.4 dB | 105 dB digital | ≈105 dB |
| 512 kHz (fMOD/16) | Modulator saturation onset | −4.1 dB | — | Corner set here (D1) |
| fMOD − 128 kHz = 8.06 MHz | Folds near fMOD | **−43.4 dB** | 35 dB notch at fMOD | **≈78 dB** |
| 2 fMOD − 128 kHz = 16.26 MHz | Folds with 0 dB modulator rejection | **−58.5 dB** | 0 dB | **≈58 dB** |

Every alias band clears Baker's ≈50 dB benchmark.

- **Chop zones** (fCHOP = 256 kHz; even multiples 512 kHz, 1.024 MHz,
  2.56 MHz …) fold with reduced digital rejection. Covered by the source
  inventory (§2), not by the filter alone.

### 1.6 fGBW: amplifier gain-bandwidth

- Baker's eq. (1): fGBW ≥ 100 · Q · G · fC.
  - For the ADA4940-2 stage (G = 2, first order, Q taken as 0.707 for margin,
    fC = 482 kHz): **≥ 68 MHz required**.
  - The ADA4940-2 has 260 MHz small-signal bandwidth at G = 1, 14.5 MHz for
    0.1 dB flatness at G = 1–2. That passes with ≥ 3.8× margin.
- **The INA163 is the weak point.** Its bandwidth is 3.4 MHz at G = 1 and
  800 kHz at G = 100, which log-interpolates to **≈1.1 MHz at G = 35**.
  - It is not a filter stage, so Baker's rule does not strictly apply.
  - Its pole adds ≈1.75° at 34 kHz, and that pole moves with part-to-part
    bandwidth spread. A ±20 % spread would mean **≈±0.35° between channels**,
    more than the ±0.1° budget.
  - This becomes open item **O1**: confirm whether the demodulator calibrates
    phase per channel (Ch0 captures the coil current alongside the pens), or
    measure the spread. Read the gain/phase plot in the INA163
    datasheet before drafting.

## 2. Out-of-band source inventory (from the earlier plan, still valid)

Baker treats noise generally ("eliminate signal-path noise when possible"). Our
section adds the board's actual sources, with where each lands after aliasing:

| Source | Frequency | Lands at | Status |
|---|---|---|---|
| DAC images in the field, k = 1 | 165.8–233.8 kHz | Above 127.7 kHz → −105 dB digital | OK |
| DAC images, k = 2–3 | 365.6–633.4 kHz | Chop-zone edges; −83 to −110 dB vs tone before the chop envelope | OK; confirm envelope from datasheet Fig. 93 |
| 6 V buck U147, synced (BUCK_SYNC) | 1.024 MHz = 4 fCHOP | DC (synchronous) | OK by design |
| 1.0 V buck U144, free-running | 1.25 MHz ± 10 % | Lower edge touches the 1.024 MHz chop band | D2 pending |
| 3.3 V / 1.8 V bucks U7, U145, free-running | 2.5 MHz ± 10 % | Includes 2.56 MHz = 10 fCHOP | D2 pending |
| FPGA PLL / DAC SPI | 49.152 MHz = 6 fMOD | DC (synchronous) | OK by design |
| ADC DCLK | 8.192 MHz = fMOD | DC, notch | OK |
| USB (asynchronous) | 48 MHz | 1.15 MHz from 6 fMOD → digital filter | OK |

## 3. Decisions

- **D1, done** (`3d5c3fb`): 330 pF C0G across each 1 kΩ ADA4940-2 feedback
  resistor, C132–C139 on all four channels, giving a 482 kHz pole.
- **Found and fixed while doing D1** (`1a4f4dc`): Ch0's ADA4940-2 was missing
  its +OUT1 → −IN1 feedback, because R113 sat in series in the output. Mention
  in §5.3 as the reason all four channels now share one input network.
- **D2, owner chose "sync to FPGA"; blocked on parts.** The TPS62130A
  (U144/U145/U7) has no sync input, only FSW select (TI SLVSAG7F). Syncing means
  replacing all three with a part that takes an external clock. That changes
  the locked power tree (#31), so it needs the contract-change process. Needs:
  a candidate part, then the owner's go-ahead.
- **D3, agreed:** the LTC1563-2 DAC reconstruction filter appears in §5.3 only
  as an image source in §2. Its design belongs to the excitation section.

## 4. Figures and tables

- **Figure 5.3a:** our version of Baker's Fig. 2. A log frequency axis marking
  fSIGNAL (34 kHz), fC (482 kHz), fPEAK (1.17 MHz), the INA163 bandwidth
  (1.1 MHz), fMOD (8.192 MHz), 2 fMOD and fGBW (ADA4940-2), with the ODR/2
  digital wall and the chop zones shaded. This one figure carries the
  method.
- **Figure 5.3b:** chain magnitude and phase. The 482 kHz pole, the INA163 and
  the RC combined, against the AD7768-4 wideband mask, with the alias-band
  attenuation of §1.5 annotated.
- **Table 5.3a:** the six frequencies, Baker's value vs ours (§1 numbers).
- **Table 5.3b:** the source inventory (§2), trimmed.
- **Re-render Figure 5.2d:** it predates the Ch0 fix and the D1 capacitors.

Both figures come from one new script under simulations/aa/ (to write), using
the first-order responses and arithmetic above.

## 5. Work items

1. **O1:** read the INA163 gain vs frequency curve near G = 35 (REF-16,
   typical performance curves) and confirm or replace the 1.1 MHz estimate. Check how the
   demodulator handles per-channel phase.
2. Read the chop-envelope attenuation from AD7768-4 Fig. 93 at 512 kHz,
   1.024 MHz and 2.56 MHz.
3. Write the simulations/aa/ script; generate Figures 5.3a/5.3b.
4. D2: shortlist a 6 V-input, ≥0.8 A buck with external sync, then raise the
   contract change for #31.
5. Draft §5.3 in the §5.2 style (prose, plain net names), following §1's
   order: about 800–1000 words, two figures, two tables. Cite Baker [REF-15]
   at each step where we follow or depart from him.
6. Re-render Figure 5.2d from `3d5c3fb` and update §5.2's receiver paragraph:
   it should mention the 330 pF feedback capacitors.

## 6. Numbers (all computed 2026-11-29)

| Value | Source |
|---|---|
| fC = 482.3 kHz; droop at 34 kHz −0.0215 dB; phase 4.03°; 1 % → 0.040°, 0.00044 dB | 1 kΩ, 330 pF; first-order |
| INA163 ≈1.11 MHz at G = 35; −0.0041 dB, ≈1.75° at 34 kHz | REF-16: 3.4 MHz (G = 1), 800 kHz (G = 100), log-interpolated |
| RC differential corner 11.88 MHz | 2 × 20 Ω, 100 pF + 470 pF/2 |
| fPEAK: INA163 1.17 MHz (4.10 Vpp), 1.40 MHz (3.4 Vpp); ADA4940-2 3.69 MHz (8.19 Vpp) | SR 15 V/µs, 95 V/µs |
| fGBW required ≥ 68.2 MHz (Q 0.707) / 48.2 MHz (Q 0.5) | Baker eq. (1) |
| Alias-band analog attenuation: −43.4 dB at 8.06 MHz, −58.5 dB at 16.26 MHz | pole + INA163 + RC |
| AD7768-4: fMOD 8.192 MHz, ODR 256 kSPS, ±0.005 dB to 102.4 kHz, 105 dB from 127.7 kHz, 35 dB notch at fMOD, saturation above fMOD/16 | Rev. D Table 1, p. 65–66 |
