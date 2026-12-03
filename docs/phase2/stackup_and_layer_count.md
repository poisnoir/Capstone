# BRD-01 — stackup and layer-count study (4 / 6 / 8 / 10)

> # DECIDED 2026-11-28 — 6 layers.
> The 4-layer tier was judged feasible, but its BGA escape had zero fabrication
> margin (§2.2); the team bought that margin for a bare-board delta of about
> $775 for six boards (§5). The study remains the 4/6/8/10 evidence trail;
> **§3.2 is the adopted stack** and §10 is its layout specification.

**Status:** design-record study, 2026-11-28. **Not a contract change.** It answers one
question: how many copper layers does BRD-01 need, and what does each tier buy?
The analysis below originally concluded **4 layers, `SIG / GND / PWR / SIG`**, on
the grounds that one unbroken return plane plus one plane for the ten non-ground
rails was sufficient and that transmission-line length and netlist density did not
force a higher tier. That conclusion is **superseded by the decision above**; the
numbers and argument are retained as evidence, not as a recommendation.

Scope limits (fixed, not reopened here): BRD-01 is one ~250 × 200 mm × 1.6 mm board
(`system_schematic.md:17`, `contract/decisions_log.md:41` row #25); the FPGA is locked
at XC7A35T-1FTG256C, 1.0 mm FTBGA (`decisions_log.md:42` row #26); the analog front
end, excitation chain, power tree (#31) and arm-only STOP (#30) are locked. A separate
FPGA-package survey is out of scope.

> **Contract note.** #25 says "zones of one **4-layer** board"
> (`contract/decisions_log.md:41`). That phrasing freezes a fabrication choice the
> design record had never derived. This study *proposes* treating the phrase as an
> evidence-backed choice; only the `contract-change` process
> (`contract/README.md:36-51`) can decide whether the wording changes. See §8.

---

## 1. Re-verified baseline

### 1.1 Commands and results (run in the study worktree, 2026-11-28)

```bash
kicad-cli sch export netlist --format kicadxml -o /tmp/brd01-net.xml \
  hardware/brd-01/kicad/brd-01.kicad_sch
python3 /tmp/parse_brd01.py          # throwaway ElementTree counts, not committed
python3 - <<'PY'                     # authoritative board state via pcbnew 10.0.8
import pcbnew
b = pcbnew.LoadBoard('hardware/brd-01/kicad/brd-01.kicad_pcb')
tr = list(b.GetTracks())
print(b.GetCopperLayerCount(), len(list(b.GetFootprints())), len(tr),
      sum(isinstance(t, pcbnew.PCB_VIA) for t in tr),
      sum(d.GetLayer() == pcbnew.Edge_Cuts for d in b.GetDrawings()))
PY
```

| Fact | Re-verified value | Note |
|---|---|---|
| Nets in export | **604** (codes 1–604, no gaps) | 229 are synthetic `unconnected-(…)` nets for no-connect pins |
| Node pins | **2153** | 1924 on the 375 connected nets, 229 on no-connect pins |
| Netlist components | **639**; 635 with a footprint | KiCad board contains **636** footprints; the board is the layout authority |
| Power/ground nets | **11 named rails, all present** | counts in §1.2 |
| Board area | 250 × 200 mm = 500 cm² = 77.5 in² | `system_schematic.md:17` |
| Density | 636 / 500 = **1.27 parts/cm²** | footprint count from `hardware/brd-01/kicad/brd-01.kicad_pcb` |
| Current PCB state | **2 copper layers (F.Cu, B.Cu), 636 footprints, 0 tracks, 0 vias, 0 Edge.Cuts drawings** | board file `layers` block lines 10–12; `general/thickness 1.6` line 6 |
| KiCad project stackup | none — no `(stackup …)` block, no layer pairs/presets | setting 4 layers in a throwaway copy writes `(stackup …)` under `(setup …)` |

> Layout has not started. There is no copper to rescue and no routing to measure;
> the layer count must be settled from constraints, not from a congestion report.

### 1.2 The 11 rails (pin counts from the netlist)

| Rail | Pins | Rail | Pins |
|---|---:|---|---:|
| GND | 444 | +5V_EXC | 31 |
| +3.3V | 123 | +5VA | 29 |
| +12VA | 50 | +6V | 29 |
| −12VA | 44 | +1V0_FPGA | 21 |
| +15V_FUSED | 41 | +1V8_FPGA | 15 |
| | | +15V | 7 |

Total 834 pin connections. This is the *named supply* set, not every power-like
net: the export also has `−15V` (8), `/driver/VMID_7V5` (21),
`/driver/BUFFER_VMID` (18), `/driver/TRIP_REF` (11), `/driver/SUM_NODE` (10),
`/receiver/ADC_VCM` (6) and `/connectors/CHASSIS` (7). Those are local analogue/
reference nets and do not need board-wide planes; the island count in §2.3 is
therefore deliberately limited to the 11 named rails.

### 1.3 FPGA ball census (U4, XC7A35T-1FTG256C) — known capture defect

**Known capture error: the exported netlist shorted the FPGA-side DAC chip-select
and SPI clock.** Net `Net-(U4B-IO_L2N_T0_34)` contains **U4.M1, U4.M2, R145.2 and
R146.1** — one source driving both series resistors. The PCB was written before
this error entered the capture and still carries the intended three separate
source nets: `/fpga/DAC_SCLK_SRC` (pad assignment U4.M1, PCB lines 16210 and
19237), `/fpga/DAC_CS_SRC` (U4.M2, lines 19247 and 130220) and `/fpga/DAC_SDI_SRC`
(U4.L4, lines 9924 and 19107). The DAC-side nets `DAC_CS`, `DAC_SCLK` and
`DAC_SDI` are already separate at U10.12/13/14 and TP200–202. **Must be fixed in
the schematic before routing**; it is not fixed here (the main checkout has
uncommitted KiCad work and this study owns no EDA file). The defect changes *net
identity*, not ball count, so the escape arithmetic below is unaffected; the
CS/SCLK timing analysis in §2.4 is done on the corrected two-net basis.

Corrected census:

| Class | Balls | Outer ring (row A/T or col 1/16) | Interior |
|---|---:|---:|---:|
| Signal nets in use — **49 distinct nets on 49 balls** after the split (M1 = SCLK, M2 = CS, L4 = SDI) | 49 | 12 | 37 |
| P/G: GND 32, +3.3V 22, +1V0_FPGA 9, +1V8_FPGA 5 | **68** | 12 | 56 |
| Unconnected | 139 | 36 | 103 |
| **Total** | **256** | 60 | 196 |

**117 of 256 balls are assigned** (49 signal + 68 P/G); 53 distinct nets are
present on those balls (49 signal + 4 supply). 139 balls are unconnected.
**93 assigned balls are interior** (37 signal + 56 P/G); only 24 are on the outer
ring. That is the BGA constraint, and it is unchanged by the capture fix.

---

## 2. Constraint inventory — what actually consumes copper

### 2.1 Routing capacity is NOT the constraint

375 connected nets across 500 cm², 1.27 parts/cm², a 250 × 200 mm canvas and only
117 of 256 FPGA balls used: there is no global congestion. The usual reason for
8+ layers — "we ran out of routes" — does not apply here.

### 2.2 FTG256 escape — two signal layers, but only just

Footprint `Package_BGA:Xilinx_FTG256` (KiCad standard library: 256 pads, 17 × 17 mm
body, 1.0 mm pitch, 0.4 mm NSMD pad, 0.05 mm mask margin).

**Legal geometry is narrower than the ideal geometry.** The project's actual
rules (`hardware/brd-01/kicad/brd-01.kicad_pro:143,145,155-158,504,511,515,517-518`)
are: one netclass "Default" with clearance 0.20, track 0.20, via 0.60 / drill 0.30;
board minimums `min_track_width 0.20`, `min_via_diameter 0.50`,
`min_through_hole_diameter 0.30`, `min_via_annular_width 0.10`,
`min_copper_edge_clearance 0.50`, `min_clearance 0.00`. A 0.20 mm track with
0.15 mm clearance and a 0.50 mm via therefore *is* legal as a netclass override,
but the default 0.20 mm clearance is not.

**Required geometry:** via **0.25 mm drill / 0.50 mm pad** (annular 0.125 mm ≥ 0.10;
aspect 1.6/0.25 = **6.4:1**), track **0.20 mm**, clearance **0.15 mm** in a new
netclass. KiCad DRC was checked with a throwaway board: a 0.25 mm drilled via is
flagged `drill_out_of_range` against the current `min_through_hole_diameter 0.30`,
so that board rule must be lowered to 0.25. OSH Park's minimum drill is 0.254 mm
(§5), so an OSH Park build rounds the drill to **0.26 mm / 0.50 mm pad** (6.15:1,
annular 0.12 mm) and lowers the same board rule to 0.26. If the team will not edit
the board rule, keep **0.30 mm drill / 0.50 mm pad** (5.33:1, annular 0.10 mm —
exactly at the minimum); this fits the channel arithmetic unchanged but is 1.6 µm
short of OSH Park's 4 mil annular ring, so OSH Park is then not an option.

**A `BGA` netclass must be created and assigned to the 117 FPGA-ball nets**, with:
`clearance 0.15 mm`, `track_width 0.20 mm`, `via_diameter 0.50 mm`,
`via_drill 0.25 mm` (or 0.26 for OSH Park). `min_clearance` is 0.00 at board level,
so 0.15 is legal; all other board minimums are met. Without this netclass the
default 0.20 mm clearance breaks the inter-via channel (below).

**Dogbone arithmetic (corrected):**

- Ball-pad radius 0.20 + via-pad radius 0.25 + clearance 0.15 = **0.60 mm**
  minimum centre distance. A diagonal dogbone offset of (0.5, 0.5) mm gives
  0.707 mm → **0.107 mm margin** to the ball and to its diagonal neighbour.
- Adjacent via pads are 1.0 mm apart → **0.50 mm edge gap**. A 0.20 mm track needs
  0.20 + 2×0.15 = **0.50 mm** → **exact fit, zero margin**. With the default
  0.20 mm clearance it would need 0.60 mm and would violate DRC; hence the netclass.
- Ball-to-ball top-layer gap is 1.0 − 0.4 = 0.60 mm; the same 0.20/0.15 trace
  needs 0.50 mm → 0.10 mm margin on the top side.

**Escape capacity (corrected).** A 16 × 16 array has **15 inter-ball gaps per edge
and 60 around the array**, not a length divided by a width. One 0.20/0.15 trace
fits per gap (two need 2×0.20 + 3×0.15 = 0.85 mm > 0.60 mm). So the physical
capacity is **60 exit channels**, not 200. The 37 interior signal exits occupy
**37/60 = 62 %** of them. Two signal layers therefore suffice on paper, but with
limited margin: the bottom-layer channel is an exact 0.50 mm fit. This is the
tightest geometric fact in the study and the first escalation trigger in §6.

Via-in-pad, blind/buried vias and HDI remain unnecessary. The 68 P/G balls need
their own vias to reach the inner planes but do not consume perimeter exit
channels; sharing planes (32 GND balls on one net, for example) keeps their via
count far below 68 if top-layer stubs are used.

### 2.3 Ten to eleven rail islands on one PWR layer

Only one layer can be a continuous reference; the ten non-ground rails live as
islands. Derivation from the actual zone sections §4 (driver, lines 142–257),
§5 (receiver, 258–314), §6 (FPGA, 315–382) and §8 (grounding, 401–423), with rail
ownership from `power_tree_v2.md:473-480` and `contract/icd/power.md:15-27`:

| Group | Rails | Islands |
|---|---|---:|
| FPGA local | +1V0_FPGA, +1V8_FPGA | 2 |
| FPGA IO / ADC IO / logic | +3.3V | 1, or 2 if split between receiver and driver ends |
| Analogue | +5VA, +12VA, −12VA | 3 |
| Excitation | +5V_EXC, +6V | 2 |
| Driver | +15V_FUSED, +15V | 2 |
| **Total** | | **10–11** |

Each island is a polygon, not a route; crossovers between islands become short
jumpers on a signal layer. Ten to eleven islands fit on one plane layer because
the rails occupy physically separate zones. A second PWR plane is not justified.

### 2.4 DAC SPI signal integrity — datasheet-based, and not the deciding constraint

Sources: `contract/system_contract.md:42` (SC-07 clock tree), `:38` (SC-05a jitter),
`system_schematic.md:369-379`, `contract/icd/dac_fpga.md:4`,
`adc_interface_closure.md:16-20`, `brd01_value_justification.md:196`, and the
DAC80508 datasheet `https://www.ti.com/lit/ds/symlink/dac80508.pdf`, SLASEL1D Rev. D
(Aug 2018), **PDF p.28, Table 7 "Programming Timing Requirements" and footnote (1)**
(read 2026-11-28).

**Real edge rate.** Table 7 footnote (1) specifies input edges as
`tR = tF = 1 ns/V` (10–90 % of VIO). At VIO = 3.3 V that is **3.3 ns**, not a
sub-nanosecond estimate. At a conservative FR4 velocity of 150 mm/ns (6.7 ps/mm):

| Route | One-way delay | Delay / tR | Critical length test (tR/6 = 0.55 ns → 82.5 mm) |
|---|---:|---:|---|
| 30 mm (short DAC SPI) | 0.20 ns | 0.06 | **below** — lumped |
| 50 mm (long DAC SPI, `system_schematic.md:369`) | 0.33 ns | 0.10 | **below** — lumped |
| 250 mm (whole-board hypothetical) | 1.67 ns | 0.51 | above, but no net is this long |

Because the real 30–50 mm routes are a sixth of the critical length or less, a
controlled 50 Ω stackup is **not required** to close timing. The 33 Ω series
resistors R145 (CS), R146 (SCLK), R147 (SDI) at the FPGA pins provide source
termination; `brd01_value_justification.md:196` states the value is *to be checked
after routing* and that no source-impedance calculation exists in the repo, so
**33 Ω is a starting value, not a proven one**. The tier does not depend on its
final value.

**SCLK ↔ SDI skew (the real hold problem).** Table 7 gives `tSDIS` = 5 ns setup and
`tSDIH` = 10 ns hold; SDI is clocked on SCLK *falling* edges. At 49.152 MHz the
half-period is 10.17 ns, leaving 0.17 ns of raw hold margin
(`system_schematic.md:374-379`). The documented fix is a ~2.5 ns delay on SDI:
setup becomes 10.17 − 2.5 = **7.67 ns** (2.67 ns margin over 5 ns) and hold becomes
10.17 + 2.5 = **12.67 ns** (2.67 ns margin over 10 ns). Track-to-track skew eats
those margins: at 150 mm/ns, a 10 mm SCLK/SDI length difference is **67 ps** and
even 50 mm is **333 ps**, both far below 2.67 ns. Matching to ~10 mm is ample;
the copper cost is a few millimetres of one signal layer.

**CS ↔ SCLK setup.** Table 7 gives `tCSS` = 13 ns, `tCSH` = 10 ns and
`tCSHIGH` = 15 ns. Since 13 ns exceeds the 10.17 ns half-period, CS must lead the
first SCLK falling edge by at least one full 20.35 ns period if SCLK free-runs, or
SCLK must be gated. With separate corrected nets (`/fpga/DAC_CS_SRC` on M2,
`/fpga/DAC_SCLK_SRC` on M1, §1.3) and matched routes (≤10 mm → ≤67 ps skew) this is
a firmware sequencing rule, not a stackup rule. Before the capture fix these two
nets were one net and no such sequencing was possible — which is why the fix is
mandatory before routing.

**ADC capture lanes and MCLK** are analysed separately in §2.5. The current
two-layer board has no adjacent plane at all: return current for any of these nets
would snake through neighbouring copper into the analogue FE. That is the
electrical reason two layers is not viable — loop area and coupling, not speed.

### 2.5 ADC lanes and fanned-out MCLK — source-synchronous, still one plane

SC-05b (`contract/system_contract.md:39`) fixes 4 active channels × 32-bit ×
256 kSPS = 32.768 Mbit/s, carried as four DOUT lanes at DCLK 8.192 MHz (122.07 ns
period, 61.04 ns half-period); `adc_interface_closure.md:18-20` and
`system_schematic.md:453-454` require the four lanes to be length-matched to DCLK.
Unlike the DAC nets, these signals are **driven from the ADC**, so source-series
termination at the FPGA cannot be used; the return path and length matching do the
work.

- **Length-matching cost.** At 150 mm/ns, 1 mm of mismatch = 6.7 ps. Even a loose
  ±10 mm match gives ±67 ps — 0.11 % of the 61 ns half-period. The repo gives no
  tighter ADC skew budget (UNVERIFIED whether ADI specifies one for this mode), so
  a ±10 mm allowance is a design proposal, not a quoted limit. Serpentining four
  lanes by up to ~10 mm consumes roughly 4 × 10 mm × 1 mm ≈ **40 mm² = 0.04 cm²**
  of one signal layer — 0.008 % of the 500 cm² board.
- **Reference plane.** DCLK/DOUT need an unbroken reference under the ADC→FPGA
  route, preferably L2 GND on L1. If placed on L4 they would reference the
  islanded L3 PWR instead — the same placement rule as the DAC SPI, not a new
  layer requirement.
- **MCLK.** SC-07 (`contract/system_contract.md:42`) has one 32.768 MHz XO driving
  the ADC through 33 Ω and the FPGA directly; SC-05a (`:38`) sets the ≤30 ps rms
  jitter target. Jitter is set by the XO and its supply, not by copper layers;
  static route skew is absorbed by the single `DAQ_phase_offset` and per-coil κ
  (`decisions_log.md:37`). One adjacent solid ground plane and local decoupling
  are what the layout must provide.

**Tier impact: none.** Five matched lanes plus MCLK occupy one short strip on L1;
they do not create a need for a third signal layer or a second plane.

### 2.6 Analogue/digital return separation — already decided, one plane suffices

`system_schematic.md:403-407` is explicit: star ground at the adapter input;
driver-zone power ground and receiver-zone analogue ground are **separate plane
regions joined at one point under the power entry, not under the ADC**; within the
receiver zone, analogue ground under INA163/ADA4940/ADC and digital ground under
ADC IOVDD/DOUT join at the ADC AGND/DGND pins. `power_tree_v2.md:386-389` reinforces
it: keep switching return currents out of the receiver ground.

The netlist has a single `GND` net (444 pins), so this is a **split pour on one GND
layer**, not multiple ground nets. Two moats and two bridges on L2 implement it.
The moats must sit between zones, never under the DAC SPI or ADC lanes, and L2 must
stay solid beneath U4 and U1. Bridge width is not specified in the repo; a ≥5 mm
neck at the star is a layout proposal (UNVERIFIED as a requirement), and it does
not change the tier.

### 2.7 Thermal — real, but handled by copper area and airflow

Eight LMH6321 output stages dissipate roughly **12–16 W** at 250 mA
(`driver_power_requirements.md:246-247`); the old discrete design was ~30 W with a
3 kg heatsink (`:83-88`). The enclosure has a fan with filter
(`system_schematic.md:416-417`) and the driver zone is ~180 cm²
(`driver_power_requirements.md:25`). Two inner copper planes spread heat; thermal
vias tie the exposed pads to L2 (§2.9). Thermal soak (`:287`) is the acceptance
test, not an extra layer.

### 2.8 EMC / ICNIRP — enclosure and shielding, not layer count

The board sits in a 400 × 300 × 150 mm aluminium box with an internal partition
and an on-board shield can between driver/DC-DC and receiver/FPGA
(`system_schematic.md:408-419`). The ICNIRP ≤27 µT field limit is set by coil
current and guard geometry, not by PCB stackup. FG coil pairs are twisted and the
pen shield terminates 360° at the FE end (`:412-415`). A solid GND layer under the
FE is useful; a sixth layer is not.

### 2.9 Other copper consumers (area, not layers)

| Consumer | Number / source | Layer-count effect |
|---|---|---|
| IEC 60601-class isolation around the ±15 V → ±12 VA converter | No on-board mains; 15 V DC input, adapter is the safety boundary. `±12VA` from U5 MGJ2D151515SC must still verify IEC 60601-class isolation (`driver_power_requirements.md:117,120-121,162`). Creepage distance **UNVERIFIED** (pollution degree / OV category not chosen) | Local keep-out around U5 and the DC input; consumes area only |
| LMH6321 PowerPAD thermal vias | 8 packages, 12–16 W total (`driver_power_requirements.md:246-247`); copper pour on exposed pads required (`system_schematic.md:450-452`). Via count **UNVERIFIED** | ~1–2 mm² per package into L2; no layer change |
| Connector fanout | 8 FG headers J20–J27 (`system_schematic.md:385-394`), pen connector, +15 V input J1, host USB-C J124, JTAG J140, XO/clock — 18 `J` references in the schematic (no arm connector: J123 was deleted by decision #37, 2026-11-29) | Perimeter routing on signal layers; no layer change |
| Test access | **23** test points in the netlist (TP200–203, TP210–217, TP760–763, TP790–792, TP820–823); TP200–202 are the DAC CS/SCLK/SDI probes (`brd01_wiring_manifest.md:271-273`), TP210–217 the fault bus (`estop_scope_change.md:337`), plus DAC probe pads (`system_schematic.md:377`) | Top-layer pads with 0.5 mm edge clearance; negligible area |
| Shield-can grounding perimeter | Can between driver and receiver zones (`system_schematic.md:408-411`) needs a stitched GND perimeter and a component keep-out under it; perimeter length **UNVERIFIED** until placement | A grounding strip on outer layers + L2; no layer change |
| Mounting holes | Board hole count/positions **UNVERIFIED**; enclosure is 400 × 300 × 150 mm (`system_schematic.md:416`) | Copper keep-out around each hole; no layer change |
| Board outline | **No `Edge.Cuts` exists** — the 250 × 200 mm size is documentation only (`system_schematic.md:17`; board file has 0 Edge.Cuts drawings) | Must be drawn before quoting; no layer change |

Together these consume a few cm² of the 500 cm² available. None of them consumes
a copper layer.

---

## 3. The four candidate stacks

All use FR4, 1.6 mm, 1 oz outer / 0.5–1 oz inner, ENIG. Geometry common to every
tier: **0.20 mm track**; **0.15 mm clearance in a dedicated `BGA` netclass**,
0.20 mm elsewhere; **0.25 mm drill / 0.50 mm pad** vias (6.4:1; 0.26 mm drill for
OSH Park, 0.30 mm drill if the board rule is not lowered); copper-to-edge ≥ 0.5 mm
(`hardware/brd-01/kicad/brd-01.kicad_pro:145`). The 60 exit channels and 10–11 PWR
islands are from §2.2 and §2.3.

### 3.1 4 layers — `SIG / GND / PWR / SIG` **(original proposal; superseded)**

| Layer | Assignment | Detail |
|---|---|---|
| L1 F.Cu | Signal, components | Nine routed fast nets: DAC CS/SCLK/SDI (separate after the capture fix), ADC DCLK + DOUT×4, MCLK; plus DRDY. All over unbroken L2. Dogbone escape for 49 signal balls. |
| L2 In1.Cu | **GND (solid)** | Driver-power / receiver-FPGA regions per §2.6, bridged once at the power entry and once at ADC AGND/DGND. No moat under U4 or U1. |
| L3 In2.Cu | **PWR islands** | 10–11 islands: +1V0, +1V8, +3.3V (1–2), +5VA, +12VA, −12VA, +5V_EXC, +6V, +15V_FUSED, +15V. |
| L4 B.Cu | Signal | 37 interior-signal exits through 60 gaps (62 % occupancy), low-speed/host/FG/pen routes, thermal copper under LMH6321. **No high-speed here** — L3 is not a continuous reference. |

**Where the analogue ground lives:** on L2, as the receiver-region polygon, joined
to the driver-region polygon only at the star under the power entry and to the ADC
digital sub-region at the ADC pins.

**Constraint removed vs 2 layers:** continuous return plane (§2.4, §2.5), a home
for 10–11 rails (§2.3), two-layer BGA escape (§2.2), heat spreading (§2.7).
**Residual:** the bottom-layer channel is an exact-fit 0.50 mm gap, and any fast
net forced onto L4 loses its GND reference.

### 3.2 6 layers — `SIG / GND / SIG / PWR / GND / SIG` **(ADOPTED)**

| Layer | Assignment | Detail |
|---|---|---|
| L1 | Signal (top components) | same as 4L |
| L2 | GND (solid, split per §2.6) | same as 4L |
| L3 | Signal (stripline between L2/L4) | optional high-speed stripline |
| L4 | PWR islands | same 10–11 islands as 4L L3 |
| L5 | GND (solid) | gives L6 a real reference |
| L6 | Signal (bottom) | escape + low-speed; high-speed allowed because L5 is solid |

**Where analogue ground lives:** L2 receiver region; L5 must not create a second
star path bypassing the §2.6 bridge — stitch L2/L5 only in the receiver/FPGA
region, never across the driver moat.

**Constraint removed vs 4L:** bottom-layer high-speed gets a solid GND reference
(L5), and one extra routing layer removes the exact-fit escape risk. That is the
only new constraint removed; nothing in §2 requires high-speed on the bottom.

### 3.3 8 layers — realistic `SIG / GND / SIG / PWR / GND / SIG / PWR / SIG`

The realistic 8-layer variant is **4 signal + 2 GND + 2 PWR**. A "6 signal + 2
plane" stack gives up return planes this board needs and is not considered.

| Layer | Assignment |
|---|---|
| L1 | Signal (top components) |
| L2 | GND solid (split per §2.6) |
| L3 | Signal stripline |
| L4 | PWR islands — analogue rails (+5VA, ±12VA, +5V_EXC) |
| L5 | GND solid |
| L6 | Signal stripline |
| L7 | PWR islands — digital/FPGA rails (+3.3V, +1V0, +1V8, +6V) |
| L8 | Signal (bottom) |

**Constraint removed vs 6L:** analogue and digital rails get separate plane layers
(useful only if `power_tree_v2.md:386-389` coupling proved unmanageable on one
plane), and two more stripline channels appear. Nothing on this schematic requires
either.

### 3.4 10 layers — `SIG / GND / SIG / PWR / GND / SIG / SIG / GND / PWR / SIG`

| Layer | Assignment |
|---|---|
| L1 / L10 | Signal, outer |
| L2 / L8 | GND (L2 split per §2.6) |
| L3 / L6 / L7 | Signal stripline |
| L4 | PWR — analogue islands |
| L5 | PWR — thin dielectric to L4 for embedded capacitance (option), or digital islands |
| L9 | PWR — digital islands |

**Constraint removed vs 8L:** a closely coupled PWR/GND pair (embedded decoupling
for the 1.024 MHz buck and 49.152 MHz SPI), a dedicated analogue plane and two more
routing layers. JLCPCB accepts >10 layers only after stackup review
(`https://jlcpcb.com/capabilities/pcb-capabilities`, read 2026-11-28). No
embedded-capacitance requirement exists in the repo; decision #26 explicitly
removed DDR3 and its 6-layer stack.

---

## 4. Gap analysis — what each step actually buys

| Step | New layers | Named constraint removed | Real on BRD-01? | Verdict |
|---|---|---|---|---|
| 2 → 4 | +1 GND, +1 PWR | No adjacent return plane for DAC SPI / ADC lanes / MCLK; no home for 10–11 rails | **Yes** — §2.3–§2.6 | Mandatory minimum |
| 4 → 6 | +1 signal, +1 GND | Exact-fit 0.50 mm BGA channel has zero margin; high-speed on B.Cu lacks a solid reference | **Conditional** — §2.2 shows 37/60 channels fit on paper | Fallback, not a current requirement |
| 6 → 8 | +1 signal, +1 PWR | Analogue and digital rails cannot coexist on one PWR layer; need 4 signal layers | **No** — 10–11 islands fit on one layer | Not needed |
| 8 → 10 | +1 signal, +1 PWR | Need embedded capacitance / third stripline pair / DDR3-class routing | **No** — #26 removed DDR3; no serial links, no HDI | No case |

**What 8 layers would buy that this board does not need:** a second PWR plane for
rail segregation, two extra stripline channels, one more routing layer.
**What 10 layers would buy that this board does not need:** a coupled
embedded-capacitance pair, a third stripline pair, a separate analogue plane. The
usual reasons for 8/10-layer boards — DDR3, high-speed serial, HDI — are absent by
decision #26 and by the netlist (no DDR3 nets, no differential serial pairs).

---

## 5. Cost and lead time (5-off, 250 × 200 mm, 1.6 mm, ENIG, impedance requested)

All web figures below were read **2026-11-28**. No third-party file is committed;
the TI datasheet used in §2.4 was read from a throwaway copy under `/tmp`.

| Tier | OSH Park (published) | PCBWay (published / estimate) | JLCPCB (estimate) |
|---|---|---|---|
| 4L | **$775 per set of 3** = **$1,550 for 2 sets (6 pcs)** — $10/in² × 77.5 in²; ENIG, 1.6 mm, FR408HR included; 9–14 calendar days | 150×100 mm fixed product **US $116**; scaled 3.33× → **UNVERIFIED (estimate) ≈ $390** for 5-off. 5 days standard / 48 h urgent | **UNVERIFIED (estimate) $250–450** for 5-off. 2–5 days applies only to ≤100×100 mm |
| 6L | **$1,162.50 per set of 3** = **$2,325 for 2 sets (6 pcs)** — $15/in² × 77.5 in²; 12–21 calendar days | 150×100 mm fixed product **US $282**; scaled 3.33× → **UNVERIFIED (estimate) ≈ $940** for 5-off. 7 days standard / 72 h urgent | **UNVERIFIED (estimate) $450–800**. 6–7 days applies only to ≤100×100 mm |
| 8L | **Not offered** (service list ends at 6 layers) | no fixed published price; **UNVERIFIED (estimate) $1,200–1,800**. 7 days / 72 h urgent | **UNVERIFIED (estimate) $900–1,500**. lead time UNVERIFIED |
| 10L | **Not offered** | no fixed published price; **UNVERIFIED (estimate) $1,800–2,800**. 10 days / 96 h urgent | **UNVERIFIED (estimate) $1,500–2,500**. lead time UNVERIFIED |

**Sources**

- OSH Park rates and services: `https://docs.oshpark.com/services/`; 4L detail,
  stackup (FR408HR, 1.6 mm, ENIG, max board 406 × 559 mm, **min drill 0.254 mm**,
  min annular ring 4 mil = 0.1016 mm): `https://docs.oshpark.com/services/four-layer/`
  (both read 2026-11-28). 8/10 layers absent from the published service list.
  OSH Park bills in multiples of three, so "5-off" means buying six boards, and its
  0.254 mm drill minimum is why §2.2 rounds the via drill to 0.26 mm for this fab.
- PCBWay fixed-size products: `https://www.pcbway.com/pcb_prototype/4_Layer_pcb/150x100mm.html`
  and `https://www.pcbway.com/pcb_prototype/6_Layer_pcb/150x100mm.html` (read
  2026-11-28; pages state "Price: US $116.00" / "US $282.00" with an ambiguous
  unit, so a live quote is required). Lead times:
  `https://www.pcbway.com/quickturn-pcb-fabrication.html` (read 2026-11-28):
  4L <1 m² = 5 days, 6–8L = 7 days, 10L = 10 days; urgent 48/72/96 h. Our 5-off
  order is 0.25 m² total, inside the <1 m² bracket. Shipping, duty and ENIG-area
  surcharges are excluded.
- JLCPCB capabilities: `https://jlcpcb.com/capabilities/pcb-capabilities`
  (read 2026-11-28): 1–32 layers, controlled impedance on even layers ≥4 at ±10 %,
  ENIG supported, max FR4 4L 663 × 593 mm / 6L+ 656 × 586 mm — 250 × 200 mm fits.
  Production times: `https://jlcpcb.com/help/article/pcb-fabrication-services-and-production-time`
  (updated 2026-11-10, read 2026-11-28): 4L 2–5 days, 6L 6–7 days, both only for
  ≤100 × 100 mm HASL boards. The quote calculator at `https://cart.jlcpcb.com/quote`
  is JavaScript-driven and its API needs a key, so **all JLCPCB prices here are
  UNVERIFIED (estimate)**.
- DAC80508 timing: `https://www.ti.com/lit/ds/symlink/dac80508.pdf`, SLASEL1D Rev. D,
  PDF p.28, Table 7 and footnote (1) (read 2026-11-28).

Cost does not decide 4 vs 6 for 5-off (a few hundred dollars against a ≤C$1000/pair
materials target); 8/10 roughly double it and add a week. The decision is made on
constraints in §2–4.

---

## 6. Recommendation (SUPERSEDED — team decided 6 layers; see banner and §10)

**Original recommendation, retained as evidence: 4 layers, `SIG / GND / PWR / SIG`.**
The team decided otherwise on 2026-11-28: the 4-layer tier was feasible on paper,
but the 0.50 mm exact-fit BGA escape channel (§2.2) carried no fabrication margin
and a respin would cost far more than the ~$775 six-board price delta (§5). The
reasoning in this section is therefore a record of the analysis, not current
guidance; §10 is the adopted specification. Write the stackup before routing so L2
is genuinely solid under U4/U1, the §2.6 moats sit between zones, and a `BGA`
netclass with 0.15 mm clearance exists before the first escape route is drawn.

**The single deciding constraint is the return path, not signal length.** With the
real 3.3 ns DAC80508 edge (§2.4), the 30–50 mm SPI routes are electrically short
and 33 Ω source termination is adequate; transmission-line length therefore does
*not* push the tier. What does push it is the need for one unbroken GND plane for
the split analogue/digital returns (`system_schematic.md:403-407`) and the ADC
capture lanes (§2.5), plus one PWR plane for 10–11 rail islands (§2.3). Those two
planes are exactly the 4-layer delta over the present 2-layer board. Decision #26
independently says the 6-layer board belonged to the discarded PS/DDR3 architecture
(`decisions_log.md:42`, `fpga_integration_options.md:31`), removing the usual
rationale for tier 2. **The tier holds even if the 33 Ω value later needs
retuning**, because the routes are lumped by the datasheet edge rate either way.

**Risks that would make 4 layers wrong**

1. **Exact-fit BGA channel.** 0.50 mm via gap versus 0.50 mm required for a
   0.20 mm / 0.15 mm trace leaves no manufacturing margin across 37 exits. This is
   the riskiest assumption in the study; if DRC or the fab cannot hold it, 6 layers
   is the fallback.
2. **Capture short.** M1 and M2 remain tied in the schematic netlist (§1.3);
   CS/SCLK sequencing is impossible until it is fixed. Blocks routing, not tier.
3. **Plane rule breaches.** A fast net on L4, or an L2 moat under a fast trace,
   removes its reference. Mitigation: keep DAC/ADC and FPGA on L1 and draw moats
   first.
4. **DRC/fab geometry.** 0.25/0.26 mm drills require lowering
   `min_through_hole_diameter`; OSH Park also needs ≥0.254 mm and ≥4 mil annular.
   Mitigation: apply the netclass/rule edits in §8 before layout.

**Escalation triggers (specific, restated for the adopted 6-layer baseline)**

- **4 → 6 — historical; this is why 6 was chosen.** The 4-layer trigger was that
  post-placement DRC might not route the 37 interior exits through the 60 gaps at
  0.20/0.15 mm, or that a fast net could not stay on L1 over unbroken L2. The team
  bought that margin up front rather than testing it, so this trigger is closed.
- **6 → 8** only if the FPGA IO count grows beyond this survey's fixed 49 used
  signal balls / 256-ball part, a second ADC is added, or an interface above
  ~100 MHz appears. A genuinely separate analogue PWR plane by contract change
  would also qualify. None is on the roadmap.
- **8 → 10** only if embedded capacitance becomes a written requirement or a
  further interface above ~100 MHz is added. Both currently contradict decision #26.

**Open question with a layer-count consequence:** none. Ground split/unified is
settled at `system_schematic.md:403-407` (split pours, one-point joins); bridge
width is an implementation detail. If a future contract change replaces the star
with an uninterrupted ground, L2 becomes a solid pour; the adopted 6-layer stack
is unaffected.

---

## 7. What was deliberately not done

- No FPGA package/vendor change, no DDR3, no HDI, no blind/buried vias.
- No controlled-impedance fee was treated as a requirement. §2.4 derives from the
  DAC datasheet that the routes are short relative to a real 3.3 ns edge; exact
  50 Ω is a net-class/dielectric choice inside the same 4 layers if desired.
- No fab quote or third-party document was committed; URLs, page and access date
  are the record.
- No KiCad file was edited. Throwaway copies under `/tmp` confirmed where KiCad
  stores the stackup and which via drills the current board rules reject.

---

## 8. Required follow-ups (proposals; owners decide)

1. **Fix the schematic capture short before routing** (§1.3): restore separate
   `/fpga/DAC_CS_SRC` (U4.M2) and `/fpga/DAC_SCLK_SRC` (U4.M1) nets, matching the
   already-correct PCB. This study does not touch the schematic.
2. **`hardware/brd-01/kicad/brd-01.kicad_pcb` / `.kicad_pro` settings:** change the
   board from 2 to 4 copper layers via Board Setup → Layers (adds In1.Cu/In2.Cu to
   the `(layers …)` block at lines 10–12); fill Board Setup → Stackup Editor so a
   `(stackup …)` block appears under `(setup …)`, with four FR4 layers summing to
   1.6 mm; name In1.Cu = GND, In2.Cu = PWR. Create the `BGA` netclass
   (clearance 0.15, track 0.20, via 0.50 / drill 0.25 mm) assigned to the 117
   FPGA-ball nets, lower `min_through_hole_diameter` from 0.30 to 0.25 (0.26 for
   OSH Park), and keep 0.5 mm copper-to-edge (`brd-01.kicad_pro:145`). Draw
   `Edge.Cuts` — there is none. Alternatively, keep 0.30/0.50 vias and change the
   fab away from OSH Park, as §2.2 requires.
3. **`docs/phase2/system_schematic.md:448`:** tick the "4-layer stackup" checkbox
   once the stackup editor above is filled, not merely when the layer count changes.
4. **`contract/decisions_log.md:41` row #25:** this study *proposes* that the
   "4-layer" phrase be read as an evidence-backed choice. Whether the wording
   changes is for the contract process: `contract-change` issue (affected text,
   old/new, reason, impact, gates), PR with VERSION/CHANGELOG/decision updates,
   two approvals, tag and arm-repo sync (`contract/README.md:36-51`). If a higher
   tier is ever chosen, that process is mandatory.
5. **ICD check:** no ICD currently states a layer count. `contract/icd/adc_fpga.md:3,21`
   and `contract/icd/dac_fpga.md:4` fix the on-board DAC/ADC wire interfaces; the
   DAC ICD should also be checked against the corrected CS/SCLK source nets.
   `contract/icd/power.md:1-9,15-27` covers rails and the isolated analogue supply;
   `contract/icd/power.md:34` is arm STOP (#30), **not** grounding. Confirm at the
   next contract review that none of these stubs acquires a stackup assumption.
6. **Fabrication release:** update `hardware/brd-01/fab/README.md:11` with the
   chosen stackup, fab house, drill geometry, date and DRC result.

---

## 9. Source map

**Repo (file:line):** `contract/README.md:36-51`; `contract/decisions_log.md:37,41,42,45,46`;
`contract/system_contract.md:38,39,42`; `contract/icd/adc_fpga.md:3,21`;
`contract/icd/dac_fpga.md:4`; `contract/icd/power.md:1-9,15-27,34`;
`contract/icd/pico_link.md`;
`docs/phase2/system_schematic.md:17,142-257,258-314,315-382,369-379,377,385-394,401-423,448,450-452`;
`docs/phase2/power_tree_v2.md:386-389,473-480`;
`docs/phase2/adc_interface_closure.md:16-20`;
`docs/phase2/brd01_value_justification.md:196`;
`docs/phase2/brd01_wiring_manifest.md:271-273`;
`docs/phase2/estop_scope_change.md:337`;
`docs/phase2/driver_power_requirements.md:25,83-88,117,120-121,162,246-247,287`;
`docs/phase2/fpga_integration_options.md:31`;
`hardware/AGENTS.md:13-16,29-35`;
`hardware/brd-01/kicad/brd-01.kicad_pcb:6,10-12,9924,16210,19107,19237,19247,130220`;
`hardware/brd-01/kicad/brd-01.kicad_pro:143,145,155-158,504,511,515,517-518`;
`hardware/brd-01/fab/README.md:11`.

**Web (read 2026-11-28):** URLs, datasheet page and fab pages are given in §2.4
and §5. Derived numbers (area, dogbone clearances, 60 exit channels, 10–11 islands,
delays, per-square-inch prices) are computed in §1–5 from those sources.

---

## 10. Adopted 6-layer layout specification

This section is the build instruction for the **decided** `SIG / GND / SIG / PWR /
GND / SIG` stack. It is self-contained: §1–§9 remain the evidence trail.

### 10.1 Layer table

| Layer | KiCad name | Function |
|---|---|---|
| L1 | F.Cu | Components, dogbone escape, 12 outer-ring signal fans, 13 interior exits (planning split), DAC CS/SCLK/SDI, MCLK. Over L2. |
| L2 | In1.Cu | **GND, solid plane carrying the moats.** Driver-zone power ground and receiver-zone analogue ground are separate regions bridged once at the star under the power entry; within the receiver, analogue and ADC-digital regions join at the ADC AGND/DGND pins (`system_schematic.md:403-407`). **Moats and their location belong on L2 only.** Keep L2 unbroken beneath U4 and U1; no moat may cross under a fast trace. |
| L3 | In2.Cu | Signal stripline between L2 GND and L4 PWR. Carries 12 interior exits (planning split) and the ADC DCLK/DOUT lanes that benefit from a stripline reference. **Reference is L2, not L4** — L4 is islanded PWR, so keep L2 solid under every L3 route. |
| L4 | In3.Cu | **PWR islands**, 10–11 of them (§10.2). No high-speed route and no second GND star here. |
| L5 | In4.Cu | **GND, solid, no moats.** Stays solid beneath U4 and U1. Stitch to L2 only inside the receiver/FPGA region; never across the L2 driver moat, which would bypass the single star. Gives L6 a continuous return. |
| L6 | B.Cu | Signal: 12 interior exits (planning split), low-speed/host/FG/pen connector routes, thermal copper under the eight LMH6321. No fast nets. Reference is L5. |

The analogue zone's ground region therefore lives on **L2** (receiver polygon,
bridged at the power-entry star and at the ADC pins); **L5 stays solid** and is
stitched to L2 only where it does not create a second return path.

### 10.2 Rail-to-layer map (L4)

| Group | Islands on L4 | Count |
|---|---|---:|
| FPGA core/aux | +1V0_FPGA, +1V8_FPGA | 2 |
| FPGA IO / ADC IO / logic | +3.3V (one island, or two if split between receiver and driver ends) | 1–2 |
| Analogue | +5VA, +12VA, −12VA | 3 |
| Excitation | +5V_EXC, +6V | 2 |
| Driver | +15V_FUSED, +15V | 2 |
| **Total** | | **10–11** |

Rail ownership: `power_tree_v2.md:473-480`, `contract/icd/power.md:15-27`;
zone placement: `system_schematic.md:142-382,401-423`.

**What must not be adjacent:**

- No fast net on L3 or L6 may use L4 as its reference; L3 references L2, L6
  references L5. PWR islands are polygons, not return planes.
- Analogue islands (+5VA, +12VA, −12VA, +5V_EXC) must not abut the switching
  islands (+6V, +15V_FUSED) without a moat/keep-out; switching returns must stay
  out of the receiver ground (`power_tree_v2.md:386-389`).
- L5 must not be stitched to L2 across the driver moat, and no second star bridge
  may be placed under the ADC. The only joins are the two in §10.1.

### 10.3 Recomputed FTG256 escape

Unchanged physical facts (§1.3, §2.2): 49 signal nets on 49 balls, 12 on the outer
ring, **37 interior exits**, and **60 perimeter channels** (15 inter-ball gaps ×
4 edges). The 68 P/G balls reach the planes through their own vias and do not
consume perimeter channels.

With L3 available, exits may split between L1, L3 and L6. Planning split (to be
confirmed by placement — layout has not started):

| Layer | Exits | Per-layer occupancy |
|---|---:|---:|
| L1 F.Cu | 12 outer-ring fans + 13 interior = 25 | **25/60 = 42 %** |
| L3 In2.Cu | 12 interior | **12/60 = 20 %** |
| L6 B.Cu | 12 interior | **12/60 = 20 %** |
| Aggregate | 49 | **49/180 = 27 %** of three signal layers × 60 gap-slots |

In the adopted stack the third signal layer is **L6 (B.Cu)**, not L4 — L4 is the
PWR island layer (§10.1). The split is a placement proposal, not a measured result.

The 62 % single-layer occupancy of the 4-layer case is gone: no signal layer now
carries more than 42 %, and total capacity is 180 gap-slots against 49 exits.

**Exact-fit channels.** The exact-fit 0.50 mm passage is no longer a constraint on
the tier or on escape capacity: it is no longer the sole path for 37 exits. Two
geometrically exact-fit locations remain and are named for the layout engineer:

- the **via-lattice gaps on L3 and L6**, where adjacent 0.50 mm via pads at
  1.0 mm pitch leave 0.50 mm, equal to the 0.20 mm track plus 2 × 0.15 mm
  clearance; these are now optional overflow, not mandatory;
- the **L1 channel beside a diagonal dogbone**, where the via annulus reduces the
  0.60 mm ball-pad gap to exactly 0.15 mm clearance on one side.

If either proves unmanufacturable, the remedy to evaluate is a smaller via pad
(requires lowering `min_via_diameter`, §10.4); any further stackup change goes back
to the team, since the tier is already decided.

### 10.4 Via and drill geometry

| Item | Value | Aspect at 1.6 mm |
|---|---|---|
| Via, general | 0.25 mm drill / 0.50 mm pad (annular 0.125 mm) | **6.4:1** |
| Via, OSH Park build | 0.26 mm drill / 0.50 mm pad (annular 0.12 mm; its minimum drill is 0.254 mm, minimum annular 4 mil = 0.1016 mm) | **6.15:1** |
| Via, no board-rule edit | 0.30 mm drill / 0.50 mm pad (annular 0.10 mm exactly; 1.6 µm short of OSH Park's annular minimum) | **5.33:1** |
| Track / clearance under the FPGA | 0.20 mm / 0.15 mm | — |
| Copper-to-edge | 0.50 mm (unchanged) | — |

**Project minimums that still block this** (`hardware/brd-01/kicad/brd-01.kicad_pro:143,145,155-158,504,511,515,517-518`):

- `min_through_hole_diameter 0.30` (line 155) rejects 0.25 and 0.26 mm drills —
  verified by throwaway-board DRC (`drill_out_of_range`). Lower it to 0.25
  (0.26 for an OSH Park build).
- `min_via_diameter 0.50` (line 158) is met **exactly** by the 0.50 mm pad and
  blocks shrinking the pad to 0.45 mm to buy channel margin. Do not change it
  without a fab conversation.
- `min_via_annular_width 0.10` (line 157) is met by 0.125 / 0.12 mm; the
  0.30 mm-drill fallback sits exactly on it.
- `min_track_width 0.20` (line 156) forbids the 0.15 mm trace used in the original
  4-layer arithmetic; 0.20 mm is the floor.
- Board `min_clearance 0.00` (line 143) permits a netclass override; the `Default`
  netclass clearance 0.20 (line 504) does **not** fit the 0.50 mm channel.
- `Default` netclass via 0.60 / drill 0.30 (lines 517–518) leaves only a 0.40 mm
  inter-via gap and must not be used under the FPGA.

**Exact netclass to create and assign:** name **`BGA`**, `clearance = 0.15 mm`,
`track_width = 0.20 mm`, `via_diameter = 0.50 mm`, `via_drill = 0.25 mm`
(0.26 mm for OSH Park), assigned to all **117 assigned U4 balls** (49 signal +
68 P/G). All other nets keep `Default`. Keep `min_copper_edge_clearance = 0.50`
(line 145).

### 10.5 Impedance position

Carry over §2.4: the DAC80508 datasheet (SLASEL1D Rev. D, PDF p.28, Table 7
footnote (1), `https://www.ti.com/lit/ds/symlink/dac80508.pdf`, read 2026-11-28)
specifies `tR = tF = 1 ns/V`, i.e. **3.3 ns** at VIO 3.3 V. At 150 mm/ns the
critical length `tR/6` is **82.5 mm**; the 30–50 mm DAC SPI routes and the ADC
lanes are shorter than that. **There is no controlled-impedance requirement.**
A requirement would appear with an interface above ~100 MHz or a route longer
than ~82.5 mm at this edge rate (or a materially faster driver).

For the 6-layer quote: request the fab's **standard 6-layer stackup** and ask them
to quote **with and without impedance control as an option** — JLCPCB lists
controlled impedance on even layers ≥4 at ±10 %, and OSH Park publishes an
impedance table — but **do not put 50 Ω on any netclass or make it a purchase
requirement**. Electrically it is optional; the return planes in §10.1 are what
matter.

### 10.6 What the extra two layers removed

- **Exact-fit escape channel:** 37 exits were confined to one bottom layer at
  62 % occupancy; they now split across three signal layers at ≤42 % each
  (§10.3). Effect: the tier no longer depends on a zero-margin passage.
- **L4-over-islanded-PWR reference:** fast nets no longer have to sit over the
  islanded PWR layer; L3 stripline references solid L2 and L6 references solid L5.
  Effect: no fast net loses its return path because of a plane split.
- **ADC-lane reference question:** DCLK + DOUT×4 can be routed as matched
  stripline on L3 over L2, instead of competing with escape on L1/L4. Effect:
  length matching (§2.5) has a dedicated, well-referenced channel.

### 10.7 Still open before routing

1. **`Edge.Cuts` does not exist** — the 250 × 200 mm outline is documentation only
   (`system_schematic.md:17`; board file lines 10–12 and 0 Edge.Cuts drawings).
2. **The project is still set to 2 copper layers** — set 4 then 6 via Board Setup
   → Layers and fill the Stackup Editor (`hardware/brd-01/kicad/brd-01.kicad_pcb:10-12`).
3. **DAC CS/SCLK capture short** — `Net-(U4B-IO_L2N_T0_34)` ties U4.M1 + U4.M2,
   feeding R145 → `DAC_CS` and R146 → `DAC_SCLK`; the PCB already has separate
   `/fpga/DAC_SCLK_SRC` (lines 16210, 19237) and `/fpga/DAC_CS_SRC` (lines 19247,
   130220). Fix in the schematic before routing (§1.3).
4. **Thermal-via arrays** under the eight LMH6321 PowerPADs: count and geometry
   **UNVERIFIED** (`system_schematic.md:450-452`,
   `driver_power_requirements.md:246-247`).
5. **Creepage/isolation figures** for U5 MGJ2D151515SC and the 15 V input:
   IEC 60601-class distances **UNVERIFIED** pending pollution degree / OV category
   (`driver_power_requirements.md:117,120-121,162`).
6. **Netclass and board-rule edits** from §10.4: create `BGA`, lower
   `min_through_hole_diameter`, and decide the 0.25 vs 0.26 drill with the fab.
