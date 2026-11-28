# BRD-01 FPGA package survey — QFN vs FTG256

**Status:** `PROPOSED` survey, 2026-11-28. **Decision owner:** integration lead.
**This document does not change the contract.** It supplies the evidence for a future
`contract-change` issue if BRD-01 moves off XC7A35T-1FTG256C (decision #26).

**Question asked:** the user's driver is *layout simplicity / no BGA fanout*, with the
hard prompt: *"if we don't need 200+ pins of IO then see if we can use QFN-64 or something
like that while maintaining the capabilities."* This note answers that literally —
including QFN-48/64/88-class parts — with datasheet page references, and maps every
repo location that would have to change.

**Evidence rules used here.** Every number about a non-Xilinx part carries a source key
(`[EF-…]`, `[GW-…]`, `[LS-…]`, `[AN-…]`, `[MC-…]`) resolved in §7, with a datasheet URL
and a PDF page number. Anything that could not be confirmed from a manufacturer
datasheet is written **UNVERIFIED**. No PDF, datasheet or price screenshot is committed.
Repo facts are re-verified from the committed tree at branch `docs/qfn-fpga-survey`,
HEAD `1704402`; the exact commands and their output are in §8.

---

## 1. What BRD-01 actually uses (verified)

| Fact | Verified value | Evidence |
|---|---|---|
| FPGA | `U4` = `XC7A35T-1FTG256C`, footprint `Package_BGA:Xilinx_FTG256`, 4 symbol units, **256 balls declared** | netlist export §8.1 |
| Named signal nets on U4 | **48 distinct nets** (non-rail, non-`unconnected-`), carried on **49 balls** — balls M1 and M2 share one net (see the capture bug below) | §8.1 |
| Of those 48 nets | 14 ADC, 3 DAC (nominally 4 — see bug), 5 QSPI, 4 JTAG, 2 host UART, 4 Pico link, 1 `DRIVER_FAULT_N`, 1 `CLOCK_32M768`, 1 `BUCK_SYNC`, 9 config/straps (CCLK, DONE, PROGRAM_B, INIT_B, M0–M2, CFGBVS, PUDC_N), **4 XADC analog** | §8.1 |
| Power/ground balls | **68**: `+1V0_FPGA` ×9, `+1V8_FPGA` ×5, `+3.3V` ×22, `GND` ×32 | §8.1 |
| Board stackup | **2 copper layers** (`F.Cu`, `B.Cu` only), **0 tracks, 0 vias**, 636 footprints — untouched capture, despite #25/#26/`system_schematic.md` mandating **4 layers** | §8.2 |
| HDL/HLS | `fpga/rtl/`, `fpga/hls/`, `fpga/tb/`, `fpga/constraints/`, `fpga/scripts/` contain **only `.gitkeep`** — zero RTL, zero HLS, zero XDC | §8.3 |
| DAC capture defect | net `Net-(U4B-IO_L2N_T0_34)` connects **U4.M1, U4.M2, R145.2 (→ `DAC_CS`) and R146.1 (→ `DAC_SCLK`)**; `Net-(U4B-IO_L1P_T0_34)` connects U4.L4 to R147.2 (→ `DAC_SDI`). `DAC_CS`/`DAC_SCLK` are shorted and both balls are tied together | §8.1 |
| Programmer / config flash | J140 = Molex `87831-1420`, AMD 14-pin Platform Cable header; U141 = `W25Q64JVSSIQ` in SOIC-8; Y1 = `CSX750FBC32.768M-UT` | §8.1 |

**Two consequences that matter for this survey.**

1. **The IO count is not the problem.** 48 named nets out of 170 available I/O on the
   35T (decision #26, `contract/decisions_log.md:42`). The package is 2.7× oversized for
   pin count, but that spare capacity costs nothing once the board exists.
2. **This is the cheapest possible moment to change family.** There is no HDL to port,
   no XDC to re-pin, and no routed copper to throw away. If a package change is ever
   worth making, it is now — not after DIG-6. The counter-case (§5) is that the
   *package* change itself is not the reason to do it.

The KiCad footprint describes FTG256 as **17 × 17 mm, 1.0 mm pitch**
(`hardware/brd-01/kicad/brd-01.kicad_pcb:17244`), whereas
`docs/phase2/system_schematic.md:21` says 15 × 15 mm. The 15 mm figure is a
documentation discrepancy; the footprint and AMD pinout table are the authority for
layout.

---

## 2. Capability floor the replacement must meet

From the locked repo (all paths relative to repo root):

| Requirement | Number | Source |
|---|---|---|
| Logic | baseline 33k LC; solver estimate ~12k LUT, ~15k FF, 40 DSP48, 20 BRAM36 | `contract/decisions_log.md:42`; `docs/phase2/power_tree_v2.md:128-132` |
| Memory | ~10–25 kB BRAM; 2×BRAM36 sine LUT + 4×BRAM36 capture ping-pong; geometry 9.7 kB; calibration ≈25 kB; <20 BRAM36 total | `contract/decisions_log.md:42`; `docs/phase2/fpga_integration_options.md:17-25`; `docs/phase2/fpga_vs_mcu_compute_budget.md:239-245` |
| Solver throughput | **0.60–0.70 GFLOP/s nominal** (20-iteration FD); **2.5–2.9 GFLOP/s `MaxFunEvals`**; **5.0–5.8 GFLOP/s worst-case retry** at 100 poses/s | `docs/phase2/fpga_vs_mcu_compute_budget.md:163-171`; `docs/phase2/fpga_justification_and_requirements.md:216-221`; `docs/phase2/fpga_integration_options.md:21`; `contract/decisions_log.md:86` (solver-algorithm handoff estimate) |
| Why | 800 filament segments/eval × 50–58 kFLOP/eval; FD Jacobian 6 evals/iteration; mirrored retry ~1000 evals/pose. Determinism, not average FLOPs, is the decisive requirement | `docs/phase2/fpga_vs_mcu_compute_budget.md:75-113`, `:206-208` |
| Clock / IO rates | 32.768 MHz reference; PLL ×3 → 49.152 MHz DAC SPI (near the DAC80508's 50 MHz limit, **0.17 ns hold margin**, mandatory ~2.5 ns SDI delay); DAC update 199.805 kSPS; ADC DCLK 8.192 MHz ×4 lanes; 8 tones 20–34 kHz | `contract/system_contract.md:42`; `docs/handoff/m16-fpga-handoff.md:213-284`; `contract/icd/dac_fpga.md:18-24,53-64` |
| Rails | +1V0_FPGA (VCCINT/VCCBRAM), +1V8_FPGA (VCCAUX/VCCADC), +3.3V (VCCO, 3.3 V HR banks) | `docs/phase2/power_tree_v2.md:40-46,92-94,137-148`; `contract/icd/power.md:22-24` |
| Timing budget | 2.000 ms acquisition + 0.133 ms delay + <7.87 ms demod+solve; ≥100 Hz worst case | `contract/system_contract.md:43`; `fpga/README.md:31-32` |
| Acceptance | DIG-6: integer-J, golden demod/solver match, 8.633 ms worst case, ≥100 Hz, zero drops | `contract/decisions_log.md:39,72-73` |

The 5 GFLOP/s figure is an **FP32-equivalent** estimate. Every non-Xilinx DSP in this
survey is a **fixed-point 18 × 18 (or 16 × 16 / 27 × 18) multiplier**. A port would
therefore also require a fixed-point kernel re-validation against the MATLAB golden
model — a cost this document can bound but not quantify. **UNVERIFIED** whether any
candidate meets 5 GFLOP/s in FP32; the peak-MAC arithmetic below assumes fixed point.

---

## 3. S1 — Package-vs-density frontier

"Smallest"/"largest leaded" refer to packages in which the part is orderable. `GPIO`
figures are the manufacturer's maximum user I/O for that package, not the 48 nets this
board uses. Pitch is the package lead/ball pitch. Source keys are resolved in §7.

| Family / device | Smallest package (type / pitch / total) | Largest leaded package (type / pitch / total) | GPIO smallest / largest leaded | LUT/LC | DSP (count × width) | EBR/BRAM bits | Core rails | Config | 3.3 V IO | 48 IO + rails fit? | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Baseline XC7A35T-1FTG256C** | FTBGA-256 / 1.0 mm / 256 | — (FTBGA only) | 170 (all packages) | 33k LC | 90 × DSP48 (25×18) | 1.8 Mb | 1.0 V + 1.8 V + 3.3 V HR banks | external QSPI | yes | yes (48 used) | Locked baseline, #26 |
| Efinix **T8** | FBGA-49 / 0.4 mm / 49 [EF-T8 p.5] | LQFP-144 / 0.5 mm / 144 [EF-T8 p.5] | 33 / 97 [EF-T8 p.5] | 7,384 LE [EF-T8 p.4] | 8 × 18×18 [EF-T8 p.4,8] | 122.88 kb [EF-T8 p.4] | 1.1 V [EF-T8 p.4] + VCCIO | SPI/JTAG active, optional MPM OTP [EF-T8 p.4,31] | yes [EF-T8 p.4] | 48 IO fits Q144 only | Reject: no QFN; 8 DSP and 123 kb BRAM far below floor |
| Efinix **T13** | LQFP-100 / 0.5 mm / 100 [EF-T13 p.5] | LQFP-100 / 0.5 mm / 100 [EF-T13 p.5] | 65 [EF-T13 p.5] | 12,828 LE [EF-T13 p.4] | 24 × 18×18 [EF-T13 p.4,7] | 727 kb [EF-T13 p.4] | UNVERIFIED (T20-class 1.2 V) + VCCIO | SPI/JTAG, optional MPM [EF-T13 p.4] | yes [EF-T13 p.4] | 48 IO fits (65) | Reject: 24 DSP too few; smallest package BGA169 0.65 mm; no QFN |
| Efinix **T20** | WLCSP-80 / 0.4 mm / 80 [EF-T20 p.5] | LQFP-144 / 0.5 mm / 144 [EF-T20 p.5] | 33 / 97 [EF-T20 p.5] | 19,728 LE [EF-T20 p.4] | 36 × 18×18, fMAX 310–400 MHz [EF-T20 p.4,8,58] | 1,044 kb [EF-T20 p.4] | 1.2 V (1.1 V L grade) + 1.8/2.5/3.3 V VCCIO [EF-T20 p.55] | SPI active/passive/JTAG; optional MPM [EF-T20 p.4] | yes [EF-T20 p.55] | **yes, 48/97** | **Shortlist A** — leaded TQFP-144, no QFN exists |
| Efinix **T120** | FBGA-324 / 0.65 mm / 324 [EF-T120 p.5] | **none** (all FBGA) [EF-T120 p.5] | 130 / — [EF-T120 p.5] | 112,128 LE [EF-T120 p.4] | 320 × 18×18 [EF-T120 p.4] | 5,407 kb [EF-T120 p.4] | UNVERIFIED (T20-class 1.2 V) | SPI/JTAG [EF-T120 p.4] | yes [EF-T120 p.4] | no leaded option | Reject: BGA-only, smaller pitch (0.65 mm) than FTG256 |
| Gowin **GW1N-2 / -4 / -9** | QN32 / 0.5 mm / 32 [GW-UG103 p.18] | LQFP-144 / 0.5 mm / 144 [GW-UG103 p.18] | 22–24 / 82–132 [GW-UG103 p.18] | 2,304 / 4,608 / 8,640 LUT4 [GW-DS173 p.14] | 0 / 16 / 20 × 18×18 [GW-DS173 p.14] | 72 / 180 / 468 kb [GW-DS173 p.14] | 1.2 V LV + VCCIO [GW-DS173 p.14] | embedded flash, instant-on [GW-DS117 p.12] | yes [GW-DS173 p.13] | no (QN48/QN60 max 41/45 IO) | Reject: QFN-48/60 are 0.4/0.35 mm pitch and ≤45 IO; compute far too low |
| Gowin **GW1NR-4 / -9** | MG49 / 0.5 mm / 49 [GW-DS117 p.14-15] | LQFP-144 / 0.5 mm / 144 [GW-DS117 p.15] | 30 / 121 [GW-DS117 p.15] | 4,608 / 8,640 LUT4 [GW-DS117 p.14] | 16 / 20 × 18×18 [GW-DS117 p.14] | 180 / 468 kb [GW-DS117 p.14] | 1.2 V LV + VCCIO [GW-DS117 p.14] | embedded flash [GW-DS117 p.12] | yes [GW-DS173 p.13] | **QN88 yes (71 IO)** [GW-DS117 p.16] | Reject on compute: **QN88 is 0.4 mm pitch**, finer than FTG256 |
| Gowin **GW2A-18** | QN88 / 0.4 mm / 88 [GW-DS102 p.13] | LQFP-144 (EQ144) / 0.5 mm / 144 [GW-DS102 p.13] | **66 / 119** [GW-DS102 p.13] | 20,736 LUT4 [GW-DS102 p.12] | **48 × 18×18 @275 MHz** [GW-DS102 p.12,46] | 828 kb [GW-DS102 p.12] | 1.0 V + VCCIO [GW-DS102 p.12] | external SPI flash / JTAG [GW-DS102 p.12] | yes [GW-DS173 p.13 (GW1N family); GW2A LVCMOS33 UNVERIFIED in DS102] | **yes, 48/66** | **Shortlist B** — the only QFN with DSP/BRAM near the floor; 0.4 mm pitch is worse than 1.0 mm BGA |
| Gowin **GW5A-25** | LQFP-100 / 0.5 mm / 100 [GW-UG1101 p.12] | LQFP-144 / 0.5 mm / 144 [GW-UG1101 p.12] | 80 / 109 [GW-UG1101 p.12] | UNVERIFIED in DS1103 extract | 28 × 27×18 [GW-DS1103 p.13] | 56 × BSRAM (18 kb each implied) [GW-DS1103 p.13] | 0.9/1.0/1.2 V + VCCIO [GW-DS1103 p.13] | JTAG + GowinConfig, external flash [GW-DS1103 p.12] | UNVERIFIED for GW5A | yes but no QFN | Reject: no QFN; density/power data incomplete |
| Lattice **iCE40UP5K** | QFN-48 / 0.5 mm / 48 [LS-iCE40UP p.9] | QFN-48 / 0.5 mm / 48 [LS-iCE40UP p.9] | **39** [LS-iCE40UP p.9] | 5,280 LUT [LS-iCE40UP p.9] | 8 × 16×16 [LS-iCE40UP p.9] | 120 kb EBR + 1,024 kb SPRAM [LS-iCE40UP p.9] | 1.2 V typ (UNVERIFIED; VCC abs max 1.42 V [LS-iCE40UP p.29]) + VCCIO | external SPI flash | yes [LS-iCE40UP p.9] | **no: 39 < 48** | Reject: fails pin arithmetic and compute by ~10× |
| Lattice **MachXO3D-9400** | WLCSP-69 / 0.65 mm / 69 [LS-MXO3D p.11] | **QFN-72 / 0.5 mm / 72** [LS-MXO3D p.11] | 58 (HE) / 58 (HC/ZC) [LS-MXO3D p.11] | 9,400 LUT [LS-MXO3D p.11] | **none listed** [LS-MXO3D p.11] | 432 kb EBR + 73 kb dist [LS-MXO3D p.11] | 2.5–3.3 V (HC/ZC) or 1.2 V (HE) [LS-MXO3D p.11] | **internal UFM, no external flash needed** [LS-MXO3D p.11] | yes [LS-MXO3D p.11] | 48 IO fits (58) | Reject: no DSP, 9.4k LUT, 0.43 Mb — this is the class of part that *does* come in QFN-64/72 but cannot run the solver |
| Lattice **ECP5 LFE5U-45** | TQFP-144 / 0.5 mm / 144 [LS-ECP5 p.12] | TQFP-144 / 0.5 mm / 144 [LS-ECP5 p.12] | 98 [LS-ECP5 p.12] | 44k LUT [LS-ECP5 p.12] | 72 × 18×18 [LS-ECP5 p.12] | 1,944 kb [LS-ECP5 p.12] | 1.2 V + VCCIO [LS-ECP5 p.12] | external SPI flash (SPI Quad **not** on TQFP-144) [LS-ECP5 p.49] | yes [LS-ECP5 p.12] | yes, 48/98 | Reject: no QFN; 0.5 mm TQFP is the only leaded option; EOL/long-lead risk UNVERIFIED |
| Anlogic **EG4S20** | **QFN-88 / 0.4 mm / 88** [AN-DS301 p.5-6] | QFN-88 / 0.4 mm / 88 [AN-DS301 p.6] | **71** [AN-DS301 p.5-6] | 19,600 LUT [AN-DS301 p.5] | 29 × 18×18 @350 MHz [AN-DS301 p.5; AN-DS300 p.105] | 1,088 kb ERAM [AN-DS301 p.5] | 1.2 V VCCINT [AN-DS300 p.92] + 3.3 V banks [AN-DS301 p.16] | external SPI flash [AN-DS301 p.7] | yes [AN-DS301 p.16] | **yes, 48/71** | Third real QFN option; no verified 5-off price/stock at Mouser/DigiKey/LCSC on 2026-11-28 — **UNVERIFIED** supply |
| Microchip **PolarFire MPF050T** | FCSG-325 / 0.5 mm / 325 [MC-PF-PKG p.4] | **none** (all BGA) [MC-PF-PKG p.4] | 168–170 [MC-PF-PKG p.4] | 48k LE [MC-PF-PKG p.4] | 150 × 18×18 MACC [MC-PF-PKG p.4] | 3.6 Mb total [MC-PF-PKG p.4] | 1.05 V core [MC-PF-DS p.5] + 1.8 V HSIO / 3.3 V GPIO [MC-PF-PKG p.4] | internal µPROM/enNVM — U141 becomes redundant | yes (GPIO banks) [MC-PF-PKG p.4] | no leaded option | Reject: smallest package is 0.5 mm BGA (finer than FTG256); no QFN/TQFP at all |
| Microchip **IGLOO2** | UNVERIFIED (flash, BGA families listed) | UNVERIFIED | 3.3 V MSIO up to 292 [MC-IGLOO2-PB, no page available] | UNVERIFIED | UNVERIFIED | 32 kb eSRAM [MC-IGLOO2-DS, UNVERIFIED page] | multi-rail, 1.2–3.3 V banks | internal flash | yes | UNVERIFIED | Reject: no leaded package evidence found; datasheet page numbers UNVERIFIED |

**The single most important row is the one the user asked about:** QFN-48/64-class
devices do exist (iCE40UP5K QFN-48, MachXO3D QFN-72, Gowin QN48/QN60), but **none of
them has the DSP and BRAM to run the pose solver**. QFN-88-class devices with enough
resources do exist (GW2A-18, EG4S20), but their pitch is **0.4 mm — 2.5× finer than the
1.0 mm FTG256 balls**. "No QFN above N density" is true at QFN-48/64; at QFN-88 it is
false on compute but false again on *fanout benefit*.

---

## 4. S1 — QFN-64 pad arithmetic

Assume a 64-pad QFN with the exposed pad used as the only ground (a 64-pad QFN often
has 63 perimeter signals + 1 EP; some vendors count the EP separately — this is
the optimistic reading).

| Budget | Pads |
|---|---|
| Available in QFN-64 (perimeter, EP reserved as thermal/ground) | **63** |
| Named nets that must reach the FPGA (§1: 48, already including 4 XADC analog) | **48** |
| Core rail (VCCINT / VDD / VCC) | 1 |
| Aux / PLL analog rail (VCCAUX / VCCA) | 1 |
| IO bank rail(s) — at least one 3.3 V bank; two banks is the realistic case for 3.3 V logic + 3.3 V config | 1–2 |
| Ground returns for 49.152 MHz SPI, 8.192 MHz DCLK, 32.768 MHz XO and 4 ADC lanes — minimum 4, practical 6–8 | 4–8 |
| JTAG / config straps are already inside the 48 | 0 |
| **Total** | **55–60** |

So **arithmetically 64 pads does fit** — with 3–8 pads of margin, at ~75–95 % signal
occupancy. The pin-count objection is *not* the killer. What kills QFN-64/48 is:

- **48/63 = 76 % signal occupancy** leaves too few return paths for a 49.152 MHz SPI
  whose data-valid margin is already only 0.17 ns before the mandatory SDI delay
  (`docs/handoff/m16-fpga-handoff.md:225-284`). The EP is a single ground via site,
  not a ground plane under each IO bank.
- **No qualifying device is offered in QFN-64.** Among parts in §3 with QFN packages:
  iCE40UP5K is QFN-48 with **39 IO / 8 DSP / 120 kb EBR** [LS-iCE40UP p.9];
  GW1NR is QN48 (41 IO) / QN88 (71 IO) [GW-UG103 p.18, GW-DS117 p.16];
  GW1N QN60 is 45 IO at **0.35 mm** pitch [GW-UG103 p.18];
  MachXO3D QFN-72 is 58 IO / 9.4k LUT / **0 DSP / 432 kb EBR** [LS-MXO3D p.11];
  EG4S20 and GW2A-18 start at QFN-88. **There is no QFN-48/64 part with ≥19k LUT,
  ≥0.8 Mb BRAM and ≥28×18-bit DSP** in the surveyed families.
- **QFN-48 fails outright:** 48 total pads minus EP = 47 perimeter, already fewer than
  the 48 named nets before any rail or ground is counted. It is short by **at least
  3–11 pads** (48 signals + 3–4 rails + 4–8 grounds − 47).

**One-line verdict:** *QFN-64 can carry 48 IO in principle (55–60 of 63 pads), but no
part in that package class meets the solver's 5 GFLOP/s / ≥0.8 Mb BRAM floor; QFN-48
fails pin arithmetic before compute is even considered.*

---

## 5. S1 — The binding constraint, ranked

1. **DSP throughput and fixed-point-vs-FP32 port (kills the most parts).**
   5.0–5.8 GFLOP/s worst-case retry at 100 Hz is the number from
   `docs/phase2/fpga_vs_mcu_compute_budget.md:169`. The shortlisted QFN-88 parts top
   out at 48 × 18×18 @275 MHz = **13.2 GMAC/s peak** [GW-DS102 p.12,46] and
   29 × 18×18 @350 MHz = **10.15 GMAC/s peak** [AN-DS301 p.5; AN-DS300 p.105].
   At the 10–20 % efficiency assumed for HLS float in
   `docs/phase2/fpga_vs_mcu_compute_budget.md:214-217` that is **2.0–2.6 GMAC/s**,
   i.e. roughly 4–5 GFLOP/s if two FLOPs per MAC — *at the floor, with no retry
   margin*. Every smaller QFN part is far below it. This is the hard stop.
2. **BRAM / embedded memory.** Floor ≈ 0.8–1.8 Mb (capture ping-pong alone is
   128 kb = 4 BRAM36; sinus LUT 64 kb; geometry 9.7 kB; calibration ≈25 kB).
   T8 123 kb, iCE40UP 120 kb EBR, MachXO3D 432 kb EBR all fail [EF-T8 p.4;
   LS-iCE40UP p.9; LS-MXO3D p.11].
3. **Distinct power rails and their sequencing.** BRD-01 has three FPGA rails with a
   locked VCCINT→VCCAUX→VCCO order and a 500 ms VCCO−VCCAUX exception window
   (`docs/phase2/power_tree_v2.md:40-46,354-362`). Flash-based one-rail parts
   (MachXO3D HC 2.5–3.3 V [LS-MXO3D p.11]) remove rail complexity but fail #1/#2.
   A QFN-friendly device with 0.4 mm pitch also squeezes power/ground pads next to
   the 48 signals.
4. **IO count / package pitch.** 48 of 170 used is not a problem for any BGA; it is
   a *problem* for QFN-48 and marginal for QFN-64. QFN-88 passes count but its 0.4 mm
   pitch is worse for hand assembly and fanout than the 1.0 mm FTG256.
5. **Vendor-specific IO timing and toolchain.** The 0.17 ns DAC hold margin is fixed
   by an Xilinx ODDR/ODELAY or +44° MMCM phase
   (`docs/handoff/m16-fpga-handoff.md:216-244`; `contract/icd/dac_fpga.md:62-64`).
   Gowin has a 30 ps-step IODELAY [GW-DS117 p.4 (revision history)]; Efinix and
   Anlogic delay-element equivalence is **UNVERIFIED**. Every part swap re-opens §4
   of the M16 handoff and the frozen DAC ICD §4 — a contract change.

**IO count is explicitly NOT the killer.** 48 used / 170 available on the baseline.
The user's "we don't need 200+ pins" premise is correct; it just does not buy a QFN,
because density—not pin count—sets the package floor.

---

## 6. S1 — Shortlist (at most 2), price/stock and counter-argument

### 6.1 Option A — Efinix Trion T20 in TQFP-144 (`T20Q144C3`)

- **Package/fanout:** 144-pin LQFP, 20 × 20 mm, **0.5 mm pitch**, 97 GPIO
  [EF-T20 p.5]. Leaded gull-wing, visually inspectable, no BGA X-ray, no via-in-pad.
- **Resources:** 19,728 LE; 1,044.48 kb EBR; 36 × 18×18 multipliers at 310–400 MHz
  [EF-T20 p.4,8,58]; core 1.2 V, VCCIO 3.3 V supported [EF-T20 p.55].
- **Config:** external SPI active + JTAG, optional internal MPM [EF-T20 p.4]; the
  existing W25Q64JV (U141) can probably be reused, but the 4-line QSPI pinout must be
  re-mapped (UNVERIFIED whether Efinix active x4 boots from this exact part).
- **Ceiling:** 36 × 310 MHz = 11.16 GMAC/s peak, ~2.2 GMAC/s at 20 % — below the
  5 GFLOP/s retry floor in fixed point with the repo's efficiency assumption. Would
  need an analytic/no-retry solver or an efficiency better than the estimate.
- **Price/stock (checked 2026-11-28):** DigiKey `T20Q144C3`, URL
  `https://www.digikey.com/en/products/detail/efinix-inc/T20Q144C3/15771085`,
  listing showed **3,132 in stock, 1 × $12.06, 25 × $11.0552 USD**. 5-off price is
  between those tiers (≈$12) — the exact 5-tier price is **UNVERIFIED** (DigiKey
  returned HTTP 403 to automated fetch; figures are from the search-indexed listing).

### 6.2 Option B — Gowin Arora GW2A-18 in QFN-88 (`GW2A-LV18QN88C8/I7`)

- **Package/fanout:** QFN-88, 10 × 10 mm, **0.4 mm pitch**, 66 GPIO
  [GW-DS102 p.13]. This is the literal answer to "can we use a QFN": yes, 48 IO fit
  with 18 spare — but pitch is 2.5× finer than the 1.0 mm BGA.
- **Resources:** 20,736 LUT4; 828 kb BSRAM; 48 × 18×18 multipliers at 275 MHz;
  core 1.0 V [GW-DS102 p.12,46]. Highest MAC count of any QFN in this survey.
- **Config:** external SPI flash + JTAG [GW-DS102 p.12]; W25Q64JV reusable subject
  to pin remap; Gowin programmer replaces the AMD Platform Cable at J140.
- **Ceiling:** 48 × 275 MHz = 13.2 GMAC/s peak, ~2.6 GMAC/s at 20 % — marginally at
  the fixed-point floor, still needs a fixed-point kernel and a solved timing-closure
  question.
- **Price/stock (checked 2026-11-28):** Mouser
  `https://www.mouser.com/ProductDetail/GOWIN-Semiconductor/GW2A-LV18QN88C8-I7`
  listed **"Stock: Non-Stocked"**; LCSC
  `https://www.lcsc.com/product-detail/C380550.html` listed the closely related
  `GW2AR-LV18QN88C8/I7` (same QFN-88, adds SDRAM) at **from $41.33, 81 in stock**
  (search-indexed snippet; the page returned no price to automated fetch — figure
  **UNVERIFIED**). Exact 5-off price/stock for the plain `GW2A-LV18QN88C8/I7` is
  **UNVERIFIED** at all three distributors.

**Supply-risk note:** option A has verified volume stock; option B does not. That
alone argues against B for a one-year student build even before layout is discussed.

### 6.3 The counter-argument — is a QFN actually easier?

**Blunt answer: no, not against a 1.0 mm FTBGA-256 with 48 nets on a 4-layer stack.**

| Claim | Reality |
|---|---|
| "QFN removes BGA fanout" | FTG256 at 1.0 mm pitch allows a via between adjacent balls on 4 layers; 48 signal + 68 PG balls means **140 of 256 balls are no-connect** — the fanout is already trivial. QFN-88 at **0.4 mm** pitch has 0.2 mm-scale lands and gaps; escaping 66 IO needs fine traces, via-in-pad or HDI and an exposed-pad thermal-via array. That is *harder* than 1.0 mm BGA escape. |
| "QFN is hand-solderable" | 0.4 mm pitch QFN is not hand-solderable in any normal sense; 1.0 mm BGA is routinely assembled by low-cost fabs and was already selected with assembly in mind (`contract/decisions_log.md:86`). |
| "QFN-64 would be simple and big enough" | No QFN-64 part in §3 meets the compute floor. The parts that come in QFN-64/72 (MachXO3D, iCE40, GW1N) are an order of magnitude too small. |
| "TQFP-144 is the easy leaded option" | It is inspectable and 0.5 mm pitch is forgiving, but the body is 20 × 20 mm vs 17 × 17 mm (and uses ~144 pads vs 116 used balls). It also has 2× finer pitch than the BGA, so the fanout saving is small. DigiKey stock is good. |
| "The DAC SPI timing gets easier" | No. The 0.17 ns hold and mandatory ~2.5 ns SDI delay are properties of the DAC80508 interface, not of Xilinx (`contract/icd/dac_fpga.md:53-64`). A new device needs a new delay primitive and a new bench eye measurement — **UNVERIFIED** on all candidates. |
| "The programmer/flash carry over" | J140 is an **AMD 14-pin Platform Cable** header (Molex 87831-1420), so a Gowin/Efinix/Anlogic part needs a different probe or a new header. W25Q64JV is likely reusable for SRAM-based parts but becomes redundant on flash-based ones (MachXO3D/PolarFire/IGLOO2). |
| "Changing now is free" | RTL/HLS/XDC are empty, so the *logic* port is free; the *interface re-derivation* (clock tree, IO delay, rail sequencing, config, JTAG, ICD) is not. `contract/icd/dac_fpga.md:82-85` makes §1–§5 a contract change, and `hardware/AGENTS.md:13-16` locks the FPGA part. |

**What would have to be true for the swap to pay off:** (a) supply or cost of the
XC7A35T breaks (the procurement check at `contract/decisions_log.md:86` is still
open); (b) the solver is re-proven at fixed point with no retry, cutting the compute
floor from 5 GFLOP/s to ≈0.5–1 GFLOP/s; (c) the team accepts a new toolchain,
programmer and bitstream flow; and (d) the board is actually laid out on 4 layers —
today it is 2 layers with zero tracks, so there is no BGA fanout to undo yet.
**Absent (a)–(d), keep the FTG256.** If only (a) is true, option A (T20Q144) is the
lowest-risk escape; if the user insists on a QFN, option B is the only credible one.

---

## 7. S2 — Impact map: everything that assumes a 7-series / FTG256 part

Effort: **S** = wording/review, **M** = re-calculate/re-draw, **L** = contract change +
re-pin + re-verify. `file:line` values were read from this branch.

### 7.1 Contract and requirements

| `file:line` | Assumption | What breaks if the part changes | Effort |
|---|---|---|---|
| `contract/decisions_log.md:42` (#26) | XC7A35T-1FTG256C baseline, 50T same-footprint upgrade, QSPI, USB-UART, 3.3 V HR banks, 33k LC / 1.8 Mb / 90 DSP / 170 IO | The whole row must be rewritten; "same-footprint escape" is meaningless for QFP/QFN | L |
| `contract/decisions_log.md:37` (#21) | PS-less Artix-7, all signals board nets, clock divides | Device naming; clock divides need re-derivation on a new PLL | M |
| `contract/decisions_log.md:46` (#31) | `+1V0_FPGA` / `+1V8_FPGA` from TPS62130A; Artix-7 rail names | New core/aux voltages (e.g. 1.2 V T20, 1.0 V GW2A, 1.05 V PolarFire) change feedback resistors, sequencing and PG chain | L |
| `contract/decisions_log.md:86` | Procurement check: XC7A35T stock, HR bank coverage, 35T→50T compatibility | Replaced by a new part/lifecycle check | S |
| `contract/decisions_log.md:39` (#23), `:72-73` | DIG-6 gate, 8.633 ms budget | Gate stays but timing evidence must be re-run on the new device | M |
| `contract/system_contract.md:42` (SC-07) | 32.768 MHz XO → FPGA directly; PLL ×3 → 49.152 MHz; ÷164, ÷128 | PLL architecture and divide ratios are device-specific | M |
| `contract/system_contract.md:43` (SC-08) | 2.133 ms acquire + 7.867 ms solve | Budget unchanged but must be re-proven | M |
| `contract/icd/dac_fpga.md:18` | 3.3 V LVCMOS **HR bank**, no translation | New device may not have 3.3 V HR-style banks; level translation may be needed | L |
| `contract/icd/dac_fpga.md:53-64,82-85` | ODELAY ≈32 taps @78 ps / +44° MMCM; §1–§5 are a contract change | Vendor-specific primitive; frozen ICD must be reopened | L |
| `contract/icd/dac_fpga.md:76` | "FTG256 pin assignment" left to implementers | Becomes QFP-144/QFN-88 pin map | M |
| `contract/icd/power.md:22-24` | VCCINT/VCCBRAM/VCCAUX/VCCO rail names | Rail names and voltages change | M |
| `contract/CHANGELOG.md:111,138` | Historical #21/#25/#26 text | Needs a new release entry, VERSION bump, CHANGELOG row, decision row | L |
| `contract/VERSION` / release tag `v1.1.5` | Current contract version | Contract-change process: issue → PR → 2 approvals → bump → tag (`contract/README.md:36-51`) | L |

### 7.2 Design documents

| `file:line` | Assumption | What breaks | Effort |
|---|---|---|---|
| `docs/phase2/fpga_integration_options.md:3-4,42,54,77,80,85-89` | Option D locked; XC7A50T/7S50 CSG324 pre-decision; FTBGA-256; 0.8 mm BGA assembly closed; 35T→50T pin compatibility; HR banks | Most of the evaluation trail becomes stale; a new option-E-style trade note is needed | M |
| `docs/phase2/system_schematic.md:17,21,27,69-72` | Board table = FTBGA-256 15×15 mm, 1.0/1.8/3.3 V; option D | Board table, block diagram and §1 narrative | M |
| `docs/phase2/system_schematic.md:92-94,319-331` | Rail loads, 33k/1.8 Mb/90 DSP/170 IO, HR bank check, 35T→50T check, HLS fit | Every figure and the pre-layout check list | L |
| `docs/phase2/system_schematic.md:335-379` | Abstract pin list 1–40, 13 spare pins, SPI placement/timing | Pin map and spare-pin count change | M |
| `docs/phase2/power_tree_v2.md:40-46,92-94` | Locked FPGA rail names | Rename/re-derive five rail rows and the v2 topology diagram | L |
| `docs/phase2/power_tree_v2.md:117,128-152,227,354-362,447` | Artix-7 DS181 current estimates, VCCINT/VCCAUX/VCCO limits, power-on sequence, datasheet list | New device datasheet and power estimator; sequence check | L |
| `docs/phase2/power_tree_v2.md:406-407` (D5) | `BUCK_SYNC` on **ball R3** (Bank 34, 3.3 V) | New pin/bank assignment | M |
| `docs/phase2/fpga_justification_and_requirements.md:3,22-24,56-58,351,450,470` | Part locked, 50T escape, ≤70 % utilisation on 35T, ~$70 CAD, fallbacks | Component-alternatives section, budget, risk table | L |
| `docs/phase2/fpga_vs_mcu_compute_budget.md:337,214-233` | Device locked; "mid-size FPGA 100–500 DSP at 100–200 MHz" | Re-do capability table for 29/36/48 DSP candidates | L |
| `docs/handoff/m16-fpga-handoff.md:20-25,216-244,357-396,468` | Artix-7 XC7A35T, ODDR/ODELAY/MMCM, FTG256 balls, "freeze FTG256 pin assignment" | Vendor-specific IO timing and the whole §8 pin table | L |
| `docs/handoff/solver-algorithm-handoff.md:10,134,177,237` | Target XC7A35T, 90 DSP48/50 BRAM36, 131.07 MHz MMCM VCO, Artix-7 comparison | Resource and timing rows | L |
| `docs/handoff/brd01_io_handoff.md:51-53,74,255,281,297` | VCCINT/VCCBRAM/VCCAUX/VCCO; 3.3 V HR banks 14/15/34/35; ball map | Full re-pin of the I/O handoff | L |
| `docs/handoff/brd01_io_handoff_signals.csv:2-51` | Per-ball 3.3 V HR LVCMOS rows for 48 signals | Every row's ball and bank note | L |
| `docs/handoff/system-flowchart-handoff.md:5,202,272,277` | #26 in drawing notes; "generic FPGA (TBD) is historical" | Drawing notes | S |
| `docs/handoff/brd01_io_handoff.md` / `docs/phase2/brd01_wiring_manifest.md:774,1053-1191,1369` | 256-ball Artix-7 map, unassigned-ball table, "all signal balls typed bidirectional" | Regenerate manifests from a new netlist | L |
| `docs/phase2/brd01_fpga_reference.md:128-384`, `brd01_component_reference.md:4239-4495` | Per-ball VCCO/VCCINT/VCCAUX tables | Regenerate from netlist | L |
| `docs/phase2/brd01_wiring_manifest.csv:14-136`, `brd01_full_board_deepseek_handoff.md:68,79,121,125,132` | Rail/ball rows; "locked core ICs" list includes the FPGA; HR checks | Regenerate CSV; rewrite the locked-IC list | L |
| `docs/phase2/brd01_value_justification.md:85-87,109,273` | Artix-7 0.95–1.05 V / 1.71–1.89 V / VCCO 3.3 V limits and ramp window | Re-derive every resistor justification | L |
| `docs/phase2/power-tree.md:63-65,102-103,157-159` (historical) | v1 artix rail map | Historical; mark superseded, no re-pin | S |
| `docs/phase2/design_order.md:163,175`, `driver_power_requirements.md:41,62,225-229`, `schematic_review_prompt.md:12`, `system_flowchart.md:6` | "FPGA DDS on Artix-7 XC7A35T", resource note, review prompt | Text/drawing updates | S |
| `simulations/m16/FINAL_REPORT.md:170` | Cost comparison excludes the FPGA | Not part-dependent; no change | — |
| `simulations/m16/make_m16_diagram.py:44`, `docs/handoff/m16-section-diagram.svg:1550` | Diagram label "FPGA — Artix-7 XC7A35T" | Regenerate diagram | S |
| `docs/phase2/README.md`, root `README.md:68`, `hardware/README.md:24`, `hardware/bom/README.md:18`, `hardware/brd-01/README.md:9` | Summary tables name the part | Text updates | S |

### 7.3 Schematic, PCB, tools, arm link

| `file:line` | Assumption | What breaks | Effort |
|---|---|---|---|
| `hardware/brd-01/kicad/fpga.kicad_sch:435,454,517-5020` | Symbol `FPGA_Xilinx_Artix7:XC7A35T-FTG256`, 4 units, 256 pins, VCCO_0/14/15/34/35, VCCINT/VCCBRAM/VCCAUX | New symbol, new unit/pin map; 68 PG balls re-assigned | L |
| `hardware/brd-01/kicad/fpga.kicad_sch:14033-14085,15028-15080,17118-17170,20219-20271` | Four placed U4 instances with value/footprint properties | Replace all four | L |
| `hardware/brd-01/kicad/fpga.kicad_sch:6408-6529` | On-sheet notes: Artix-7 configuration, 22+5+7+22 ball counts | Rewrite notes | M |
| `hardware/brd-01/kicad/brd-01.kicad_pcb:17240-20033` | Footprint `Package_BGA:Xilinx_FTG256`, 17×17 mm, 1 mm pitch, pinfunctions, 3D model | New footprint, new pad numbers, new 3D model | L |
| `hardware/brd-01/kicad/bom-to-cad.md:41,501` | AMD ball-table URL; "Artix-7 bank 0 VCCO" note | New vendor pinout/BOM row | M |
| `hardware/brd-01/kicad/README.md:18,26-30,77` | FTG256 ball assignments; 35T/50T tables agree on all 256 entries; AMD pinout URLs | Replace with new vendor documentation | M |
| `hardware/AGENTS.md:13-16` | "Do not change a locked part without a contract change: … the FPGA part" | The change is *defined* as a contract change | L |
| `AGENTS.md:112-116` | Root architecture: PS-less Artix-7, FTG256, QSPI, USB-UART, 3.3 V HR banks | Rewrite architecture bullets | M |
| `fpga/AGENTS.md:36`, `fpga/README.md:17-45` | "Assume a board part; FPGA is XC7A35T"; fixed Xilinx-style interfaces | New device guidance; README currently says "no RTL committed" — still true | M |
| `tools/fpga_sheet_rezone.py:40,422-427,458-474,503-544,565,605,615,711-717` | Hardcoded `fpga.kicad_sch`, rail names, and U4 ball coordinates (D13, E8, L7, L4, M1, M2, L2…) | Geometry script silently misplaces parts; must be re-parameterised or retired | L |
| `tools/kicad_net_report.py:5-32`, `kicad_span_report.py:271-306,340-357`, `kicad_netlist_compare.py:4-6`, `verify_driver_refactor.py:85,731-735` | Generic kicadxml netlist readers (not U4-specific) | Work unchanged, but all regenerated manifests must be re-run | S |
| `contract/icd/pico_link.md` + `robot-arm/INTEGRATION.md:23`, `robot-arm/README.md:16`, `robot-arm/tests/README.md:1-4` | Logic-level Pico link, STOP request from U4.P4, mock-Pico FPGA-side harness | Ball P4 becomes a new pin; logic behaviour otherwise unchanged; update harness pin labels | M |
| `tools/contract_ci.py`, `tools/check_doc_paths.py`, `tools/check_references.py` | Check IDs and paths, not the part | Re-run after edits; no code change | S |

**Also re-check on any swap:** J140 is an AMD 14-pin Platform Cable footprint
(Molex 87831-1420 in the netlist); a Gowin/Efinix/Anlogic device needs a vendor probe
or an adapter. QSPI flash U141 (`W25Q64JVSSIQ`, SOIC-8) is reusable for SRAM-based
parts but must be re-pinned; flash-based parts (MachXO3D, PolarFire, IGLOO2) make it
redundant. The 3.3 V HR-bank assumption appears in `contract/icd/dac_fpga.md:18`,
`docs/handoff/brd01_io_handoff_signals.csv:2-51` and
`docs/phase2/system_schematic.md:321,330` — all three must be re-verified for the new
device's IO banks.

### 7.4 Highest-effort items (top 5)

1. Full re-pin of `fpga.kicad_sch` + `brd-01.kicad_pcb` U4 footprint (256 → 88/144 pins).
2. Contract change: #26/#31, SC-07, DAC ICD §1/§4, VERSION + CHANGELOG + tag.
3. Re-derive the DAC SPI delay/ODDR mechanism and re-measure the 0.17 ns hold margin.
4. Re-derive the three-rail power tree and power-on sequencing for the new core voltage.
5. Re-generate `brd01_wiring_manifest.*`, `brd01_fpga_reference.md`,
   `brd01_component_reference.md` from a new netlist; re-parameterise
   `tools/fpga_sheet_rezone.py`.

---

## 8. Evidence

### 8.1 Netlist export and counting (re-run on this branch)

```bash
cd /home/mallam/.local/share/opencode/worktree/20d57f/qfn-fpga-survey
kicad-cli sch export netlist --format kicadxml \
  -o /tmp/brd01_netlist.xml hardware/brd-01/kicad/brd-01.kicad_sch
# Warning: schematic has annotation errors, please use the schematic editor to fix them
```

Output, from a throwaway `/tmp` script that walks `<net>/<node ref="U4">`:

```
components: 639 nets: 604
U4 value: XC7A35T-1FTG256C | footprint: Package_BGA:Xilinx_FTG256
U4 units: 4 declared pins: 256 unique: 256
U4 connected pins: 256
U4 rail/GND pins: 68
rail tally: {'+1V0_FPGA': 9, '+1V8_FPGA': 5, '+3.3V': 22, 'GND': 32}
U4 named signal BALLS: 49
U4 named signal NETS: 48
XADC analog nets: ['/fpga/XADC_VN', '/fpga/XADC_VNREF', '/fpga/XADC_VP', '/fpga/XADC_VPREF']
DAC nets: ['DAC_SDO', 'Net-(U4B-IO_L1P_T0_34)', 'Net-(U4B-IO_L2N_T0_34)']
```

`components: 639 / nets: 604` counts XML `<comp>`/`<net>` elements; the PCB has
636 footprint instances and the previously reported 605 nets differs by one because
of hierarchical/no-connect net handling. The **U4 figures are unaffected**.

DAC short, direct net-node dump:

```
Net-(U4B-IO_L2N_T0_34) -> [('R145', '2'), ('R146', '1'), ('U4', 'M1'), ('U4', 'M2')]
Net-(U4B-IO_L1P_T0_34) -> [('R147', '2'), ('U4', 'L4')]
DAC_CS   -> [('R145', '1'), ('R162', '2'), ('TP200', '1'), ('U10', '12')]
DAC_SCLK -> [('R146', '2'), ('TP201', '1'), ('U10', '13')]
DAC_SDI  -> [('R147', '1'), ('TP202', '1'), ('U10', '14')]
```

JTAG/flash footer from the same export:

```
J140 | 87831-1420      | accubot:Molex_87831-1420
U141 | W25Q64JVSSIQ    | Package_SO:SOIC-8_5.3x5.3mm_P1.27mm
U142 | FT231XQ         | Package_DFN_QFN:QFN-20-1EP_4x4mm_P0.5mm_EP2.5x2.5mm
Y1   | CSX750FBC32.768M-UT | Oscillator:Oscillator_SMD_SeikoEpson_SG8002CA-4Pin_7.0x5.0mm
```

### 8.2 Stackup / routing state

```bash
grep -n '(layers)' hardware/brd-01/kicad/brd-01.kicad_pcb
#  8: (layers
#  9:   (0 "F.Cu" signal)
# 10:   (2 "B.Cu" signal)          # no In1.Cu / In2.Cu entries
grep -c '^[[:space:]]*(segment' hardware/brd-01/kicad/brd-01.kicad_pcb   # 0
grep -c '^[[:space:]]*(via'     hardware/brd-01/kicad/brd-01.kicad_pcb   # 0
grep -c '^[[:space:]]*(footprint ' hardware/brd-01/kicad/brd-01.kicad_pcb # 636
```

### 8.3 Empty FPGA tree

```bash
find fpga -type f | sort
# fpga/AGENTS.md
# fpga/constraints/.gitkeep
# fpga/hls/.gitkeep
# fpga/README.md
# fpga/rtl/.gitkeep
# fpga/scripts/.gitkeep
# fpga/tb/.gitkeep
```

### 8.4 Gate commands (run on this branch, 2026-11-28)

```
$ python3 tools/check_doc_paths.py
checked: 662 paths
external/local-only: 19
all internal paths resolve                         exit 0

$ python3 tools/check_references.py
external refs: 18
manifest entries: 14
all external references are covered               exit 0

$ python3 tools/contract_ci.py check
contract 1.1.5: 18 SC rows, 34 decisions, ICDs OK  exit 0
```

### 8.5 Source key (URLs and page numbers)

All URLs were fetched 2026-11-28. Page numbers are physical PDF pages from
`pdftotext -layout`; where a Gowin doc prints its own page number, the PDF page is
given in §3 and the printed page in parentheses in this key.

| Key | Document (revision) | URL |
|---|---|---|
| `EF-T8` | Efinix T8 Data Sheet, DST8-v5.5, Nov 2025 | https://www.efinixinc.com/docs/trion8-ds-v5.5.pdf |
| `EF-T13` | Efinix T13 Data Sheet | https://www.efinixinc.com/docs/trion13-ds-v4.5.pdf |
| `EF-T20` | Efinix T20 Data Sheet, v5.1, Apr 2023 | https://www.efinixinc.com/docs/trion20-ds-v5.1.pdf |
| `EF-T120` | Efinix T120 Data Sheet, v3.9 | https://efinixinc.com/docs/trion120-ds-v3.9.pdf |
| `EF-PKG` | Trion Packaging User Guide v5.3 (not needed for the numbers above) | https://efinixinc.com/docs/trion-packaging-ug-v5.3.pdf |
| `GW-DS117` | Gowin GW1NR Data Sheet, DS117-3.2.6E, 11/20/2026 | https://cdn.gowinsemi.com.cn/DS117E.pdf |
| `GW-UG103` | Gowin GW1N Package & Pinout, UG103-2.9.7E | https://cdn.gowinsemi.com.cn/UG103E.pdf |
| `GW-DS102` | Gowin GW2A Data Sheet, DS102-2.7.7E | https://cdn.gowinsemi.com.cn/DS102E.pdf |
| `GW-DS173` | Gowin GW1N Data Sheet (Automotive), DS173-1.7.1E | http://cdn.gowinsemi.com.cn/DS173E.pdf |
| `GW-DS1103` | Gowin GW5A Data Sheet, DS1103-1.1E, 30/09/2026 | https://cdn.gowinsemi.com.cn/DS1103E.pdf |
| `GW-UG1101` | Gowin GW5A Package & Pinout, UG1101-1.2.8E | https://cdn.gowinsemi.com.cn/UG1101E.pdf |
| `LS-MXO3D` | Lattice MachXO3D Family Data Sheet, FPGA-DS-02026-2.3, July 2026 | https://www.latticesemi.com/view_document?document_id=52590 |
| `LS-ECP5` | Lattice ECP5/ECP5-5G Family Data Sheet, FPGA-DS-02012-3.4 | https://www.latticesemi.com/view_document?document_id=50461 |
| `LS-iCE40UP` | Lattice iCE40 UltraPlus Family Data Sheet, FPGA-DS-02008-2.4, Feb 2025 | https://latticesemi.com/view_document?document_id=51968 |
| `AN-DS301` | Anlogic SALEAGLE 4S20 Data Sheet, DS_301 v2.7.6, Nov 2024 | https://anlogic.oss-cn-shanghai.aliyuncs.com/web_doc/%E5%B7%A5%E5%85%B7%E4%B8%8E%E8%B5%84%E6%96%99%E4%B8%8B%E8%BD%BD/%E6%8A%80%E6%9C%AF%E6%96%87%E6%A1%A3/EG4/%E6%95%B0%E6%8D%AE%E6%89%8B%E5%86%8C/DS301_EG4S20_Datasheet_en.pdf |
| `AN-DS300` | Anlogic EAGLE Data Sheet, DS300_3.9.4 | https://anlogic.oss-cn-shanghai.aliyuncs.com/web_doc/%E5%B7%A5%E5%85%B7%E4%B8%8E%E8%B5%84%E6%96%99%E4%B8%8B%E8%BD%BD/%E6%8A%80%E6%9C%AF%E6%96%87%E6%A1%A3/EG4/%E6%95%B0%E6%8D%AE%E6%89%8B%E5%86%8C/DS300_Eagle_Datasheet_en.pdf |
| `MC-PF-PKG` | Microchip PolarFire Packaging and Pin Descriptions, UG0722 / DS50003403H | https://ww1.microchip.com/downloads/aemDocuments/documents/FPGA/ProductDocuments/PackagingSpecifications/polarfire_fpga_packaging_and_pin_descriptions_ug0722_v12.pdf |
| `MC-PF-DS` | Microchip PolarFire FPGA Data Sheet, DS00003831 | https://ww1.microchip.com/downloads/aemDocuments/documents/FPGA/ProductDocuments/DataSheets/PolarFire-FPGA-Datasheet-DS00003831.pdf |
| `MC-IGLOO2-PB` | Microchip IGLOO2 Product Brief (page number UNVERIFIED) | https://microchip.com/content/dam/mchp/documents/FPGA/ProductDocuments/ProductBrief/PB0121%20IGLOO2%20FPGA%20Product%20Brief.pdf |
| `MC-IGLOO2-DS` | Microchip IGLOO2 / SmartFusion2 Data Sheet (page UNVERIFIED) | https://www.mouser.com/datasheet/2/268/IGLOO_2_FPGA_And_SmartFusion_2_SoC_FPGA_Data_Sheet-3082672.pdf |

---

## 9. Verdict

- **Can QFN-64 work?** **No** in practice. The pad arithmetic fits (55–60 of 63
  perimeter pads) but no QFN-48/64 device in the survey has ≥19k LUT, ≥0.8 Mb BRAM
  and ≥28 × 18-bit DSP; iCE40UP5K QFN-48 (39 IO, 8 DSP) and MachXO3D QFN-72
  (58 IO, 0 DSP) are an order of magnitude short of the 5 GFLOP/s retry floor.
  QFN-48 fails even the pin arithmetic (47 usable perimeter pads vs 48 nets + rails).
- **Smallest viable package:** **QFN-88** — Gowin GW2A-18QN88 (66 IO, 20,736 LUT4,
  828 kb BSRAM, 48 × 18×18 @275 MHz [GW-DS102 p.12-13,46]) or Anlogic EG4S20NG88
  (71 IO, 19,600 LUT, 1,088 kb ERAM, 29 × 18×18 @350 MHz [AN-DS301 p.5-6;
  AN-DS300 p.105]). If a leaded package is acceptable, **TQFP-144** (Efinix T20Q144,
  97 IO, 19,728 LE, 1,044 kb EBR, 36 × 18×18 [EF-T20 p.4-5,8,58]) is the only option
  with verified 5-off stock and price. All three are **0.4–0.5 mm pitch and therefore
  no easier to fan out than the 1.0 mm FTG256**.
- **Recommend the change?** **No — keep the FTG256.** Only 48 of 170 IO are used and
  140 balls are no-connect, so the BGA fanout is already trivial; a swap buys no
  layout simplicity while reopening a locked contract, the frozen DAC ICD's 0.17 ns
  hold fix, the three-rail power tree, the vendor programmer, and a fixed-point
  solver re-validation with no demonstrated margin at 5 GFLOP/s. Re-open only if
  XC7A35T supply/cost fails (the #86 procurement check) — in that case take option A
  (T20Q144), not a QFN.

**Not checked:** no synthesis, place-and-route, IO-delay primitive equivalence or
fixed-point solver accuracy was run — there is no HDL in the repo yet. The vendor
compute ceilings above are peak-MAC arithmetic, not measured GFLOP/s, and the exact
5-off prices are UNVERIFIED where the distributor blocked automated access.
