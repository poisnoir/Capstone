# Phase 2 report — §5.3 ADC Anti-Aliasing Filter (paste-ready text)

> Report text for §5.3, following Baker (TI SLYT626, REF-15). Figure 5.3a (5.3b, in-band zoom, cut for length)
> come from `simulations/aa/aa_filter.py` (numpy + matplotlib); every number in
> the text is printed by that script. Plan and sources:
> `docs/handoff/report-5-3-adc-antialiasing-plan.md`. Hardware state: KiCad
> `hw/brd01-root-signals` at `3d5c3fb`.

---

## 5.3 ADC Anti-Aliasing Filter

We designed the receiver's anti-aliasing filter with the frequency-domain method
of the course reference (Baker, TI SLYT626). It checks six frequencies in turn
(Table 5.3a). The key difference from Baker's SAR example is our sigma-delta
AD7768-4. It samples internally at fMOD = 8.192 MHz, and its digital filter,
identical on every channel, attenuates everything above 127.7 kHz by at least
105 dB. The analog filter therefore only has to protect the bands the digital
filter cannot reach: those near fMOD and 2·fMOD.

**[Figure 5.3a]**

*Figure 5.3a: Frequency map of one pen channel (after Baker's Fig. 2): each
analog stage, the combined response, and the alias bands.*

The filter is a single pole: 330 pF across each 1 kΩ feedback resistor of the
ADA4940-2 driver, giving fC = 482 kHz. This sits just below the 512 kHz
(fMOD/16) the AD7768-4 datasheet recommends to prevent modulator saturation. We
kept it first-order deliberately. Each extra analog pole would add phase
mismatch between channels, and the demodulator must hold that within ±0.1°. The
same pole is on all four channels, including the coil-current reference, so its
4° of phase at 34 kHz cancels in the demodulated phase difference.

The fixed in-band droop (−23.8 mdB at 34 kHz) fails Baker's literal 1-LSB test.
However, it is absorbed by the per-coil calibration factor κ, so we applied the
test to drift instead: a 1 % component shift moves the gain by 0.44 mdB and the
phase by 0.04°. The INA163's own bandwidth (≈1.5 MHz at G = 35) adds a further
1.3° of lag that is also calibrated out. We kept the INA163 for its 1 nV/√Hz
noise.

**Table 5.3a: Baker's six design frequencies, reference example vs. BRD-01**

| | Baker (SAR example) | BRD-01 receiver |
|---|---|---|
| fSIGNAL | 1 kHz | 34 kHz (tones 20–34 kHz) |
| fLSB | 1.04 kHz at 1 LSB | Drift: 0.44 mdB, 0.04° per 1 % shift |
| fC | 10 kHz, 4th order | 482 kHz, 1st order |
| fPEAK | 87.5 kHz | 1.17 MHz (INA163), 3.69 MHz (ADA4940-2) |
| fS, alias margin | 100 kHz; ≈50 dB at Nyquist | 8.192 MHz; 76 dB near fMOD, 56 dB near 2·fMOD |
| fGBW | ≥1.31 MHz (2.7 MHz used) | ≥68 MHz (260 MHz used) |

On-board interference was checked the same way. The DAC images arrive at least
65 dB below the tone, and every clock derived from the 32.768 MHz oscillator
aliases to DC. The exceptions are the free-running 1.0/1.8/3.3 V converters,
whose switching can fall in the ADC's chopping zones. They will be checked on
the bench until they are synchronised to the FPGA.
