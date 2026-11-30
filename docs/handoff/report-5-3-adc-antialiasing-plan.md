# Plan: Phase 2 report §5.3 "ADC Anti-Aliasing Filter"

**Written:** 2026-11-29. **Status:** plan; nothing in §5.3 is drafted yet.
**Source state:** KiCad `hw/brd01-root-signals` at `f263a40`; AD7768-4 datasheet
Rev. D (`docs/reference/ad7768-ad7768-4.pdf`, local-only, manifest REF-07/REF-14).

§5.2 deliberately left the filter maths to this section. §5.3 has to answer one
question for the reader: *what stops out-of-band energy from folding onto the
eight 20–34 kHz tones, and how do we know it is enough?*

## 1. The story the section tells

1. **Why the problem is small.** A sigma-delta ADC changes where anti-aliasing
   happens. The AD7768-4 samples at fMOD = 8.192 MHz (MCLK 32.768 MHz, fast mode)
   and its wideband digital filter does the real work. That filter is flat to
   0.4 × ODR = 102.4 kHz (±0.005 dB), −3 dB at 0.433 × ODR, and 105 dB down from
   0.499 × ODR = 127.7 kHz. A SAR at 256 kSPS would instead need a matched
   5th–6th-order analog filter per channel. Source: `adc_justification.md` §9a,
   `tone_plan.md` §5, datasheet Table 1 / p. 65.
2. **Why phase matching decides the architecture.** The demodulator needs
   inter-channel phase within ±0.1°. A digital filter is bit-identical across
   channels, so it adds no mismatch. Only the analog part can, and keeping that
   part to a single low-order pole keeps the mismatch negligible.
3. **The three alias zones the analog filter still has to cover**
   (datasheet p. 65–66):
   - **Modulator zone.** There is no rejection near 2 × fMOD = 16.384 MHz or
     other even multiples, and only a 35 dB notch at fMOD itself.
   - **Chop zone.** fCHOP = fMOD/32 = 256 kHz. Bands of ±f3dB around even
     multiples of fCHOP (512 kHz, 1.024 MHz, 1.536 MHz …) fold into the passband
     with reduced rejection.
   - **Saturation zone.** Full-scale tones above fMOD/16 = 512 kHz can saturate
     the modulator. The datasheet's remedy is a first-order filter with its
     −3 dB corner at 512 kHz.
4. **What the board actually has.** Each channel's only filter is the RC
   network at the ADC input: 2 × 20 Ω series, 2 × 470 pF to ground and 100 pF
   across the pair. In Figure 5.2d, pen 1's are R124/R125, C125/C126 and C127.
   - Differential corner: 1 / (2π · 40 Ω · 335 pF) ≈ **11.9 MHz**.
   - Common-mode corner: ≈ 16.9 MHz.
   - In band: 0.00 dB and −0.16° at 34 kHz, with ≈ 0.002° mismatch for 1 %
     parts. This is negligible.
   - Out of band: −0.01 dB at 512 kHz, −1.7 dB at fMOD and −4.6 dB at 2 × fMOD.

   This network is mainly the AD7768-4's charge-kickback reservoir. As an
   anti-aliasing filter it does almost nothing below 10 MHz.
5. **The gap and how we close it.** The datasheet recommends a 512 kHz corner;
   the board's is about 23 times higher. §5.3 should argue this one of two ways
   (see decision D1):
   - **(a) Justify the current network by inventory:** list every out-of-band
     source, show where it lands after aliasing, and show its level there
     (§2 below).
   - **(b) Add the recommended pole:** about 310 pF across each 1 kΩ ADA4940-2
     feedback resistor gives 512 kHz. That costs 3.8° of common phase at 34 kHz
     and about 0.04° of mismatch with 1 % C0G parts, which fits the ±0.1°
     budget and is identical across the eight tones of one channel, so κ
     calibration absorbs the common part.

## 2. Out-of-band source inventory (the core table of §5.3)

| Source | Frequency | Where it lands after aliasing | Level / margin | Status |
|---|---|---|---|---|
| DAC images in the field, k = 1 | 165.8–233.8 kHz | Above 127.7 kHz, so removed by the digital filter (−105 dB) | −49 dB vs tone before the coil's +f gain | OK |
| DAC images, k = 2 and k = 3 | 365.6–433.6 kHz and 565.4–633.4 kHz | Edges of the 512 kHz chop zone, reduced rejection | −83 to −110 dB vs tone (LTC1563 4th-order + ZOH), before the chop envelope | OK, confirm envelope value from datasheet Fig. 93 |
| 6 V buck U147, synced (BUCK_SYNC) | 1.024 MHz and harmonics | 1.024 MHz = 4 × fCHOP; harmonics are multiples of fCHOP, so they alias to DC, not the tones | Depends on coupling | OK by design: the synchronous clock tree puts these spurs at DC |
| 1.0 V buck U144, free-running | 1.25 MHz ± 10 % | 1.125–1.375 MHz; the lower edge touches the 1.024 MHz ± 102 kHz chop band | Depends on coupling | **Check** |
| 3.3 V / 1.8 V bucks U7, U145, free-running | 2.5 MHz ± 10 % | 2.25–2.75 MHz **includes 2.56 MHz = 10 × fCHOP**; could fold onto tone bins | Depends on PSRR and layout | **Risk**; see D2 |
| DAC SPI / FPGA PLL | 49.152 MHz = 6 × fMOD | Even multiple of fMOD, so it aliases exactly to DC (synchronous) | — | OK by design |
| ADC DCLK | 8.192 MHz = fMOD | DC; 35 dB notch | — | OK |
| USB (FT231X, asynchronous 12/48 MHz) | 48 MHz | 1.152 MHz from 6 × fMOD, then removed by the digital filter | — | OK |
| Front-end wideband noise (INA163, ADA4940-2) | DC to amplifier bandwidth | Folds from 2 × fMOD ± 102 kHz and the chop zones | Needs the INA163 bandwidth at G = 35 (datasheet not local) | **Compute** |

## 3. Decisions needed before drafting

- **D1. Current RC network only (justify by inventory), or add a 512 kHz pole
  (≈310 pF across each ADA4940-2 feedback resistor, four channels)?**
  Recommendation: **add the pole**. It is the datasheet's stated protection
  against modulator saturation. It costs one C0G part per amplifier leg and does
  not touch the ADC drive network. It also turns rows 4–5 and 9 of the table
  from "depends on coupling" into a computed margin. This is a schematic change
  on `receiver.kicad_sch`, so it needs the owner's approval.
- **D2. Free-running bucks.** Sync U7/U145/U144 to an FPGA clock that avoids
  fCHOP multiples, or show by measurement or PSRR that their ripple at the ADC
  input is below the noise floor. Recommendation: list as a bench check in
  §5.3, no change yet; revisit if D1 = no.
- **D3. Scope.** Keep the DAC reconstruction filter (LTC1563-2) out of §5.3
  except as the image-level source in the table. It belongs to the excitation
  section.

## 4. Figures and tables

- **Figure 5.3a: Alias-zone map.** A frequency axis from DC to 20 MHz (log),
  showing the passband, the fCHOP even multiples, fMOD/16, fMOD and 2 × fMOD,
  with each §2 source drawn as a marker. This one figure carries the argument.
- **Figure 5.3b: Analog chain response.** Magnitude (and phase to 200 kHz) of
  the RC network alone vs with the D1 pole, plotted against the datasheet's
  wideband-filter mask.
- **Table 5.3: The §2 inventory**, trimmed to the rows a reader needs.
- Optional: a small inset of the RC network cropped from Figure 5.2d, or a
  pointer back to it.

Both figures come from one script, `simulations/aa/aa_filter.py` (to write):
first-order and amplifier responses plus the image and alias arithmetic used
above. No KiCad change is needed for the figures.

## 5. Work items

1. Fetch the INA163 datasheet (REF-08) and read off its −3 dB bandwidth and
   noise at G = 35. Compute the folded noise from the 2 × fMOD and chop zones
   relative to the 5.3 pT input-referred floor.
2. Read the chop-envelope attenuation from datasheet Fig. 93 at 512 kHz,
   1.024 MHz and 2.56 MHz. Finish the §2 "level" column.
3. Write `simulations/aa/aa_filter.py`. Generate Figures 5.3a/5.3b as PNGs.
4. Get D1–D3 decided. If D1 = add pole: a KiCad change on
   `hw/brd01-root-signals` (4 × 2 C0G, value from the script), ERC/netlist
   gates, and re-render Figure 5.2d.
5. Draft §5.3 text in the same style as §5.2 (prose, plain net names). Target
   about 600–800 words, two figures and one table.
6. Bench plan for Phase 3, listed in the section: inject tones at 512 kHz,
   2.56 MHz, fMOD ± 30 kHz and 2 × fMOD ± 30 kHz into one channel; measure the
   aliased level in the 20–34 kHz bins.

## 6. Numbers already established (with sources)

| Value | Source |
|---|---|
| fMOD 8.192 MHz, decimation ×32, ODR 256 kSPS, fast mode | `tone_plan.md` §5; `contract/icd/adc_fpga.md` |
| Wideband filter: ±0.005 dB to 0.4 × ODR, −3 dB at 0.433 × ODR, 105 dB from 0.499 × ODR, group delay 34/ODR = 132.8 µs | datasheet Rev. D Table 1, p. 65 |
| fCHOP = fMOD/32 default; saturation corner fMOD/16 = 512 kHz; fMOD notch 35 dB; 2 × fMOD 0 dB | datasheet p. 65–66 |
| RC network 20 Ω / 470 pF / 100 pF per channel | `system_schematic.md` §5.1; receiver sheet |
| LTC1563-2 60 kHz 4th-order; DAC update 199.805 kSPS; image at 165.8 kHz −35.3 dB | `system_schematic.md` §4.3 |
| Buck frequencies: U147 1.024 MHz synced; U144 1.25 MHz; U7/U145 2.5 MHz | `power_tree_v2.md` |
| Phase budget ±0.1° inter-channel | `adc_justification.md` §8 |
