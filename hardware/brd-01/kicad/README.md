# BRD-01 KiCad project

**150 mA RMS revision.** See the [updated electrical design and outstanding approvals](../../../docs/phase2/brd01_150mA.md).

**Engineering review.** Read the [electrical findings and release holds](../../../docs/phase2/brd01_review.md) before ordering or using the board. The [annotation map](reference-map.csv) translates earlier references.

Open [brd-01.kicad_pro](brd-01.kicad_pro) in KiCad **10.0.8** with the
official 10.0.8 symbol and footprint libraries installed. The root schematic
contains five populated sheets. Signals that cross sheets
(`DRIVER_FAULT_N`, `BUCK_SYNC`) use hierarchical labels and
sheet pins on the root; power rails use power symbols. The connectors sheet
keeps the C2 (pen 1) and C4 (pen 2) harnesses as wired blocks.
Title block rev **0.1**; KiCad ERC reports **zero violations** on the full
hierarchy. The schematic is complete as an engineering draft and carries the
following release holds.

| Page | Sheet | Captured | Open |
|---|---|---|---|
| 2 | Power | Fused entry and corrected TVS polarity, unswitched +15 V_FUSED driver rail, board-local overcurrent fault bus (no arm-stop latch, #37), FPGA rail sequencing, +5VA regulator fed from +6 V via FL2, and the approved MGJ2D151515SC/LT3045EDD-1#TRPBF/LT3093EMSE#TRPBF ±12VA chain | Verify converter headroom and combined receiver and driver load against the 67 mA per-rail rating. Verify startup, rail load and dissipation against the 67 mA per-rail rating, clamp/release time, restart behavior and input protection; fault-bus capture at U503.R1 (no arm STOP on BRD-01, #37). The 3.15 A fuse cartridge is a recorded deviation from the 3.00 A spec. |
| 3 | Driver | DAC80508, eight 60 kHz reconstruction filters, coil outputs and sense returns, sense summer, individual comparator test nets, nominal 253 mA prototype trip, nominal 280 mA peak LMH6321 clamps and a shared active-low fault output to the FPGA | Measure prototype command scaling and loop compensation with the coil and cable, verify coil-return midpoint impedance, LMH6321 clamp tolerance and thermal validation, trip threshold tolerance, and fault-bus capture at U503.R1 (the arm-latch/STOP path was removed by #37). Confirm the summer scale and phase on the bench. The loaded comparator network predicts 252.7 mA peak. Verify its tolerance and the separate buffer clamp on the bench. |
| 4 | Receiver | AD7768-4 in four-lane SPI-control configuration, ADR434 reference, Ch0 current sense, Ch1 pen 1, Ch2 pen 2 and Ch3 fixed-reference paths; three INA163UA (U404/U406/U408) and two dual ADA4940-2ACPZ (U405/U407), matching the BOM-to-CAD ±12VA load check | Ch2 gain equals Ch1's (closed); the Ch3 reference-coil front end stays in the board design but its parts are **DNP lines in the BOM** — not ordered or assembled. Verify ADC settling, reference buffer stability and phase matching. |
| 5 | FPGA | FTG256 ball assignments, QSPI and JTAG, shared clock, USB-UART (no Pico link, #37) | Verify timing, rail transients and [bypass placement](#artix-7-power-and-placement) on the target device. Program FT231X CBUS2 for VBUS sensing and verify USB ESD and power-off behavior. |
| 6 | Connectors | Eight keyed FG headers, two pen panel connectors and JST harnesses, C2 (pen 1) and C4 (pen 2) as wired harness blocks, provisional JST GH header for the reference coil, plus USB-C with data and CC ESD clamps (Pico header deleted by #37) | Freeze pen and reference polarity and verify mating harnesses and shield termination. Approve USB shield bonding, enclosure fit and FG mating hardware. |

The BRD-01 draft uses the LTC1563-2 high-speed unity-gain application and the
LMH6321 single-supply ground-pin bias configuration. The driver and receiver
still need circuit review before layout. See [LTC1563-2 data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/156323fa.pdf)
and [LMH6321 data sheet](https://www.ti.com/lit/ds/symlink/lmh6321.pdf).

The 35T and 50T FTG256 tables agree on all 256 ball entries and the KiCad
symbol matches their pin names. The FPGA user signals and QSPI use 3.3 V
HR Banks 14, 15 and 34. Migration still needs implementation timing and
power verification. See the [XC7A35T table](https://download.amd.com/adaptive-socs-and-fpgas/developer/adaptive-socs-and-fpgas/package-pinout-files/a7packages/xc7a35tftg256pkg.txt)
and [XC7A50T table](https://download.amd.com/adaptive-socs-and-fpgas/developer/adaptive-socs-and-fpgas/package-pinout-files/a7packages/xc7a50tftg256pkg.txt).

The FPGA sheet and USB-C CC resistors use standard 0603 footprints for
the digital resistors and small bypass capacitors. The FPGA sheet uses
0805 for 4.7 µF and 10 µF and 1210 for 47 µF and 100 µF. These assignments are
for layout. Confirm effective capacitance at the rail voltage when
selecting the exact capacitor part numbers.

The receiver and driver use 0603 for the small signal resistors and
capacitors, 0805 for 1 µF, 1206 for 10 µF, and 1 mm exposed pads for
driver probe points. Check resistor matching, capacitor dielectric and
effective capacitance when selecting orderable parts. Driver shunts
reserve provisional 2512 footprints pending part selection. The
coil-coupling capacitors use the 22 µF 1210 population. Verify biased capacitance and phase margin. C202 and
C315 have provisional 1000 µF Panasonic parts and footprints.

The power sheet assigns 0603 through 1210 footprints to regulator and
interlock passives. Qualify the two ±12VA output capacitor groups at
their actual bias voltage. Each LDO requires at least 10 µF effective
output capacitance. Place C208/C209 by U202 and C217/C218 by U205, with the
OUTS connection taken at the local capacitor pad.
[LT3045-1 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/30451fa.pdf) ·
[LT3093 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/lt3093.pdf)

L205 and L206 use Coilcraft XFL4020-222MEC with the KiCad
`Inductor_SMD:L_Coilcraft_XxL4020` footprint. TI lists the 2.2 µH
XFL4020-222 family for the TPS62130A and recommends the nominal
2.2 µH / 22 µF output filter combination. Check peak current and
transient response against the implemented FPGA rail loads.
[TPS62130A datasheet](https://www.ti.com/lit/ds/symlink/tps62130a.pdf) ·
[Coilcraft XFL4020-222](https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xfl/xfl4020/xfl4020-222/)

### Sheet index

Capture is complete: every on-board symbol carries a value and a footprint.
The [BOM-to-CAD ledger](bom-to-cad.md) records the part evidence and the
release verification left on each lot. The rail authority is
[power_tree_v2.md](../../../docs/phase2/power_tree_v2.md) (decision #31); netlist
truth is [brd01_wiring_manifest.md](../../../docs/phase2/brd01_wiring_manifest.md).
[power-tree.md](power-tree.md) is the SUPERSEDED v1 record, not a rail authority.

| Page | Sheet | Contents |
|---|---|---|
| 2 | Power | Adapter entry, protection and EMI filter, unswitched `+15V_FUSED` driver rail, board-local fault bus (no arm latch, #37), FPGA rail sequencing, +5VA from `+6V` and the approved ±12VA chain |
| 3 | Driver | DAC80508, eight 60 kHz filters, eight current loops, sense summer, comparators and open-drain fault bus |
| 4 | Receiver | AD7768-4, ADR434 reference, Ch0 current sense and Ch1–Ch3 sensor front ends |
| 5 | FPGA | FTG256 ball map, QSPI, JTAG, clock, USB-UART (no Pico link, #37) |
| 6 | Connectors | FG headers, pen panels, wired C2/C4 harness blocks, reference header, USB-C and ESD (Pico header deleted by #37) |

No E-stop mushroom or relay remains on the power sheet. The board has no
panel E-stop, no Pico link and no arm-stop latch (#37): arm STOP belongs to the
independent manipulator, and the +15 V_FUSED driver rail is unswitched. The pen
mini-XLR stays in the BOM as panel hardware.

### Library setup and checks

The project tables resolve `accubot` relative to `${KIPRJMOD}` at
[the shared hardware library](../../kicad/lib/). No global `accubot` table,
plugin, 3D model, or external CAD download is needed. To add more selected
parts in one batch, first check the official libraries against manufacturer
pin tables and package drawings, then curate only missing or incorrect
definitions directly in the shared library and update the ledger. Do not
commit downloaded libraries, datasheets, or per-part import projects.

From the repository root:

```bash
kicad-cli --version
kicad-cli sch erc --exit-code-violations -o /tmp/opencode/brd01-setup-erc.rpt hardware/brd-01/kicad/brd-01.kicad_sch
kicad-cli pcb drc --exit-code-violations -o /tmp/opencode/brd01-setup-drc.rpt hardware/brd-01/kicad/brd-01.kicad_pcb
mkdir -p /tmp/opencode/brd01-symbol-svg
kicad-cli sym export svg --output /tmp/opencode/brd01-symbol-svg hardware/kicad/lib/accubot.kicad_sym
```

KiCad ERC reports zero violations on rev 0.1. F201 carries the Schurter `0001.2509`
3.15 A time-delay cartridge as its MPN field; the 3.15 A rating is a recorded
deviation from the 3.00 A spec that the power owner accepted. The active-low
overcurrent bus `/DRIVER_FAULT_N` reaches the FPGA (`U503.R1`) and the U301, U304, U308 and U310
comparators. The former power-sheet latch consumer (`U752`) and the whole arm
STOP chain were deleted with the arm link (#37); `U503.P4` is a no-connect. The
field rail stays live. The board-local fault response still needs
fault-injection validation. The prototype loop uses AC-coupled command scaling, a DC feedback path and provisional PI compensation. The summer uses a nominal gain of −2.000 from each input. Measure phase margin, tracking gain and polarity before operating the full array.
A nominal small-signal check used the captured 10 kΩ/100 nF sense path,
parallel 10 MΩ feedback and 330 kΩ/150 pF compensation, a one-pole 10 MHz
gain-bandwidth OPA192 model, an ideal buffer, and a legacy 70 µH + 2 Ω coil
approximation with
1 Ω shunt and 100 µF series coupling. The reduced closed-loop polynomial
has no right-half-plane poles. Its upper unity crossover is about 70 kHz
with about 80° nominal phase margin. The calculated shunt-current gain
from the filter output is 0.118 A/V at 20 kHz and 0.114 A/V at 34 kHz, so
150 mA RMS requires about 1.80–1.86 V peak at that node. Set initial DDS
amplitude below the nominal trip and trim against the shunt measurement.
Cable parasitics, real buffer and sense-amplifier dynamics, saturation,
capacitor ESR and rail transients are outside this reduced model. **Re-run this
check with the locked FG coil (79 µH / 2.9 Ω, decision #27) before using its
crossover numbers for component selection.**

The blank PCB
reports `invalid_outline` until layout adds a real outline. Put only the
released fabrication package in [fab](../fab/).

Setup verification also used a disposable project at the same relative paths
with only the standard global KiCad tables. All 19 units of the 15 curated
symbols loaded; removing the project symbol table produced 19 library errors.
Numbered symbol pins matched numbered footprint pads for the 8 official and
15 curated table pairings, including the JST pen header, and for the separate
ST TVS mapping. The follow-up ST and JST checks also verified pad geometry.

A later disposable schematic checked the JTAG symbol, panel mini-XLR, and
three draft symbols. All five resolved through the project table and
exported to the netlist. Only the panel mini-XLR and JTAG header appeared
in the fixture BOM.

Two disposable boards with outlines reported zero DRC violations: one with
`accubot:RECOM_RV-1515D_DIP24`, and one with `accubot:ST_SMBJ_DO-214AA_DS1283`
and the official JST pen header. These smoke checks verify library use, not
BRD-01 circuit capture, layout readiness, or pen harness qualification.

## Artix-7 power and placement

The [FPGA sheet](fpga.kicad_sch) uses the XC7A35T-FTG256 population
from the Artix variation in `205221c`. The table counts only FPGA bypass
capacitors. Each converter retains its own 22 µF output capacitor.

| Rail | FPGA allocation | Placement |
|---|---:|---|
| +1V0_FPGA | 168.28 µF | C515–C520 and C521 at VCCINT. C528 and C529 at VCCBRAM (E10/F11). |
| +1V8_FPGA | 67.91 µF | C542–C546, C549 and C547 at VCCAUX. Place C548 at the XADC supply and return (G8/G7). |
| +3.3V | 149.12 µF | Assign C509/C510 and C511–C514 to bank 14, C522/C523 and C524–C527 to bank 15, C530/C532 and C534/C536/C538/C540 to bank 34, C531/C533 and C535/C537/C539/C541 to bank 35. C550 serves bank 0, C551 serves the HR banks and C552 is shared bulk. |

Keep C504 at the U502 flash supply. R525 connects the unused thermal
diode pair U503.K7/K8 to ground through 0 Ω. Place TP504 (1.0 V), TP505
(1.8 V), TP506 (3.3 V) and TP507 (ground) near U503 for rail measurements.

Update the PCB from the schematic before placement. Check the 26 new
footprints and 15 package changes. Verify effective capacitance under
bias, startup and load-step response before release. The 50T option
requires a separate power and decoupling review.
