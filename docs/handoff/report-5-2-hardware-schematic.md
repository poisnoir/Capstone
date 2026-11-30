# Handoff: Phase 2 report §5.2 "Hardware Schematic"

**For:** whoever edits the Phase 2 report (Google Doc, §5.2). **Source state:**
KiCad branch `hw/brd01-root-signals` at `f263a40` (not merged); paste-ready section text in `docs/phase2/report_section_5_2.md`. **Written:**
2026-11-29.

The report text lives in the team's Google Doc, which is not reachable from the
repo tools. This file gives the section plan, the numbers with their sources,
and the commands that regenerate the three figures.

## 1. Section plan

1. Rename the heading **"5.2 PCB"** to **"5.2 Hardware Schematic"**.
2. One opening paragraph: BRD-01 is one 6-layer board with five child sheets
   (`power`, `driver` with eight `driver_channel` instances, `receiver`, `fpga`,
   `connectors`). FG-01 and the pen stay passive. There is no arm connector: the
   FPGA streams pose to the host PC over USB-C `J124`, and the PC drives the Pico
   (#37).
3. **Figure 5.2a** (root sheet), then one paragraph walking the signal path in
   the order the figure shows it:
   FPGA → DAC SPI → driver → `FG0–7_OUT/RETURN` → FG-01 coils; pen and
   reference coils → receiver → AD7768-4 data/control bus → FPGA → USB-C → PC.
   `CURRENT_SUM` carries driver current sense to ADC Ch 0. `BUCK_SYNC` and
   `DRIVER_FAULT_N` are the only control lines to the power sheet.
4. **Figure 5.2b** (one of eight drive channels, `/driver/CH0/`): DAC output →
   LTC1563-2 4th-order Butterworth → OPA192 current loop → LMH6321 → FG coil;
   TLV3201 overcurrent comparator onto the fault bus. State "×8, identical".
5. **Figure 5.2c** (receiver): pen input clamps → INA163 (gain 35) →
   ADA4940-2 → AD7768-4; Ch0 current sense, Ch1 pen 1, Ch2 pen 2, Ch3 fixed
   reference.
6. A short stack-up and power paragraph (numbers in §2).
7. Leave filter maths to §5.3 and FPGA timing to §5.4. Refer to them as `§5.3`
   and `§5.4`.

Caption style already used in the report: `Figure 5.2a: …` (colon after the
number).

Suggested captions:

- **Figure 5.2a:** BRD-01 root sheet. Signal path FPGA → driver → FG-01, pen →
  receiver → FPGA, host link over USB-C; power above.
- **Figure 5.2b:** One of the eight identical coil-drive channels (CH0 shown).
- **Figure 5.2c:** Receiver: INA163 → ADA4940-2 → AD7768-4, four channels.

## 2. Numbers and where they come from

| Claim | Value | Source |
|---|---|---|
| Layer count and stack | 6 layers, `SIG / GND / SIG / PWR / GND / SIG` | `contract/decisions_log.md` #36; `docs/phase2/stackup_and_layer_count.md` §3.2 |
| Pen noise floor vs budget | σ_B ≈ 5.3 pT at 20 kHz vs ≤26 pT required at 150 mm | `docs/phase2/pen_link_budget.md` §"150 mm/B"; `docs/phase2/frontend_requirements.md` |
| +6V rail load | 0.33 A typ, 0.71 A max (= 0.49 A buck inputs + 0.22 A LDO pass-through) | `docs/phase2/power_tree_v2.md` "+6V (sum)" table; `docs/phase2/system_schematic.md` §2 |
| +6V buck sync | `BUCK_SYNC` = 32.768 MHz ÷ 32 = 1.024 MHz into U147 (TPSM63604) EN/SYNC | `docs/phase2/power_tree_v2.md` |
| Excitation | 1× DAC80508 + 8× LTC1563-2, 8 tones 20–34 kHz | `contract/decisions_log.md` #19 |
| Schematic state | ERC 0 errors / 0 warnings; 593 nets, 625 parts | commit `d43789d` and `2f573b8` messages |

Do not quote the ERC or net counts in the report as final. They describe the
unmerged branch.

## 3. Regenerating the figures

From a checkout of `hw/brd01-root-signals`:

```bash
cd hardware/brd-01/kicad
kicad-cli sch export pdf -o brd-01.pdf brd-01.kicad_sch
pdftoppm -r 200 -png -f 1  -l 1  brd-01.pdf fig-5-2a   # root sheet
pdftoppm -r 200 -png -f 3  -l 3  brd-01.pdf fig-5-2b   # /driver/ (overview)
pdftoppm -r 200 -png -f 4  -l 4  brd-01.pdf fig-5-2c   # /driver/CH0/
pdftoppm -r 200 -png -f 12 -l 12 brd-01.pdf fig-5-2d   # /receiver/ (crop to the pen 1 lane + AD7768-4)
```

The page numbers are those of the PDF export at `2f573b8`. Confirm with
`pdftotext -f N -l N brd-01.pdf - | grep Sheet:`. Crop the root page to the
drawing area (the title block adds nothing). Do not commit the PNGs or the PDF.

## 4. Known gaps to keep out of the report

- `brd-01.kicad_pcb` still carries the pre-hierarchy net names (`DAC_CS`, not
  `/DAC_CS`) until someone runs Update PCB from Schematic in the GUI. There is no
  board outline yet (`system_schematic.md` notes the 250 × 200 mm size is
  documentation only).
- The receiver sheet's title block still says "Contract v1.0.0".
