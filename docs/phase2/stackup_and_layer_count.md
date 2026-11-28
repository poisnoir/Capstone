# BRD-01 — stackup and layer-count study (4 / 6 / 8 / 10)

**Status:** design-record study, 2026-11-28. **Not a contract change.** It answers one
question: how many copper layers does BRD-01 need, and what does each tier buy?
**Verdict up front: 4 layers, `SIG / GND / PWR / SIG`.** 6 buys optionality this
board does not use. 8 and 10 buy nothing that is on the schematic.

Scope limits (fixed, not reopened here): BRD-01 is one ~250 × 200 mm × 1.6 mm board
(`system_schematic.md:17`, `contract/decisions_log.md:41` row #25); the FPGA is locked
at XC7A35T-1FTG256C, 1.0 mm FTBGA (`decisions_log.md:42` row #26); the analog front
end, excitation chain, power tree (#31) and arm-only STOP (#30) are locked. A separate
FPGA-package survey is out of scope.

> **Contract note.** #25 says "zones of one **4-layer** board"
> (`contract/decisions_log.md:41`). That phrasing freezes a fabrication choice the
> design record had never derived. If a later tier is chosen, #25 must go through the
> `contract-change` process (`contract/README.md:36-51`); the wording change is listed
> in §8, not made here.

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
| Nets in export | **604** (codes 1–604, no gaps) | The brief's "605" is off by one against this export; no net was dropped — 229 are synthetic `unconnected-(…)` nets for no-connect pins |
| Node pins | **2153** | matches the brief exactly |
| Connected nets | **375** (1924 pins) | 229 single-pin no-connect nets are not routed |
| Netlist components | **639**; 635 with a footprint | KiCad board contains **636** footprints; the board is the layout authority |
| Power/ground nets | **11 named rails, all present** | counts in §1.2 match the brief exactly |
| Board area | 250 × 200 mm = 500 cm² = 77.5 in² | `system_schematic.md:17` |
| Density | 636 / 500 = **1.27 parts/cm²** | `hardware/brd-01/kicad/brd-01.kicad_pcb` footprint count |
| Current PCB state | **2 copper layers (F.Cu, B.Cu), 636 footprints, 0 tracks, 0 vias, 0 Edge.Cuts drawings** | board file `layers` block lines 10–12; `general/thickness 1.6` line 6 |
| KiCad project stackup | none — no `(stackup …)` block, no layer pairs/presets | setting 4 layers in a throwaway copy writes `(stackup …)` under `(setup …)`, confirming where it belongs |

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

Total 834 pin connections. Note this is the *named supply* set, not every
power-like net: the export also has `−15V` (8), `/driver/VMID_7V5` (21),
`/driver/BUFFER_VMID` (18), `/driver/TRIP_REF` (11), `/driver/SUM_NODE` (10),
`/receiver/ADC_VCM` (6) and `/connectors/CHASSIS` (7). Those are local analogue/
reference nets and do not need full board planes; they are routed as pours or
traces. They are listed so the island-count arithmetic below is not mistaken for
an exhaustive net census.

### 1.3 FPGA ball census (U4, XC7A35T-1FTG256C)

| Class | Balls | Outer ring (row A/T or col 1/16) | Interior |
|---|---:|---:|---:|
| Signal nets in use | 49 balls / **48 distinct nets** (net `Net-(U4B-IO_L2N_T0_34)` occupies M1 and M2) | 12 | 37 |
| P/G: GND 32, +3.3V 22, +1V0_FPGA 9, +1V8_FPGA 5 | **68** | 12 | 56 |
| Unconnected | 139 | 36 | 103 |
| **Total** | **256** | 60 | 196 |

117 of 256 balls are assigned (the brief's "116" counts distinct nets, not balls);
**93 of the assigned balls are interior** and cannot be routed radially on the top
layer. That is the real BGA constraint.

---

## 2. Constraint inventory — what actually consumes copper

### 2.1 Routing capacity is NOT the constraint

375 connected nets across 500 cm², 1.27 parts/cm², and a 250 × 200 mm canvas:
there is no global congestion. Even the FTG256 is sparsely used (117/256 balls).
Routing capacity never enters the tier decision. This is stated plainly because
the usual reason for 8+ layers — "we ran out of routes" — does not apply here.

### 2.2 FTG256 escape — real, and it needs exactly **two signal layers**

Footprint `Package_BGA:Xilinx_FTG256` (KiCad standard library, 256 pads, 17 × 17 mm
body, 1.0 mm pitch, 0.4 mm NSMD pad, 0.05 mm mask margin). Dogbone arithmetic:

- Via 0.20 mm drill / 0.45 mm pad (aspect 1.6/0.20 = **8:1**; 0.25 mm drill → 6.4:1).
- Ball-pad radius 0.20 mm + via-pad radius 0.225 mm + 0.15 mm clearance = 0.575 mm
  minimum centre distance. Diagonal dogbone offset (0.5, 0.5) mm gives 0.707 mm →
  **0.13 mm margin** on the tightest ball, and the same to the diagonal neighbour.
- Adjacent via pads are 1.0 mm apart → 0.55 mm edge gap. A 0.15 mm trace with
  0.15 mm clearance each side needs 0.45 mm → fits in one inter-via channel.
- Escape capacity around a 16 × 16 array: four edges × 15 mm / 0.30 mm channel
  ≈ **200 exit channels**. Interior signals needing an exit: **37** (the 12 outer-ring
  signals fan out on the top layer directly). Occupancy ≈ 18.5 %.

So one signal layer for dogbones + one signal layer for the exit routes is enough.
There is no need for a third routing layer, and via-in-pad / blind vias / HDI are
not required. The 68 P/G balls tie to the plane directly and do not consume exit
channels; that is what keeps the count low.

### 2.3 Eleven rails and plane islands

Only **one** layer can be a continuous reference plane; the other ten supplies have
to live as islands. Minimum island count on a PWR layer, from the zone layout in
`system_schematic.md:13-37` and the rail ownership in `power_tree_v2.md:473-480`:

- FPGA-local: +1V0_FPGA, +1V8_FPGA (2)
- FPGA + ADC IO + logic: +3.3V (1; 123 pins, may need 2 islands if the receiver and
  driver ends are far apart → count 2)
- Analogue: +5VA, +12VA, −12VA (3)
- Excitation: +5V_EXC, +6V (2)
- Driver: +15V_FUSED, +15V (2; the adapter input and the eight LMH6321 channels are
  at opposite ends)

**≈ 11–13 islands** on one PWR layer. Each island is a polygon, not a route; the
few crossovers between islands go to a signal layer as short jumpers. Plane islands
are not a reason for a second PWR plane — the rails are in physically separate zones.

### 2.4 High-speed reference integrity — 50 Ω is not the requirement

From `system_schematic.md:369-379`, `contract/system_contract.md:39,43`,
`adc_interface_closure.md:16-20` and `brd01_value_justification.md:196`:

- 49.152 MHz SCLK/CS/SDI, 20.345 ns period, 10.17 ns half-period, **10 ns `tSDIH`**
  and 0.17 ns uncompensated hold margin, recovered by ~2.5 ns SDI delay.
- 33 Ω series at R145/R146/R147 at the FPGA pin (source termination).
- ADC DCLK 8.192 MHz on four lanes; MCLK 32.768 MHz; 30 ps rms jitter target for
  104 dB (1 ns would give 73.4 dB). AD7768-4 group delay 34/ODR = 133 µs.
- DAC SPI is a 30–50 mm on-board trace (`system_schematic.md:369`).

Propagation on FR4 at ~150 mm/ns (6.7 ps/mm, stripline-like):

| Length | One-way delay | Round trip | vs. 0.5 ns edge |
|---|---:|---:|---:|
| 30 mm (DAC SPI short) | 0.20 ns | 0.40 ns | 0.4× |
| 50 mm (DAC SPI long) | 0.33 ns | 0.67 ns | 0.67× |
| 250 mm (worst-case board) | 1.67 ns | 3.33 ns | 3.3× |

The full-board number crosses the usual "transmission line if delay > tr/6" test,
but the actual SPI route does not, and even the worst case settles in **3.33 ns**,
one third of the 10 ns hold budget. With source-series termination the load is
matched at the source, so reflections are absorbed after one round trip; exact
50 Ω control buys nothing at these edge rates. **A continuous return plane matters
more than a controlled impedance.** MCLK jitter is set by the XO and its supply,
not by layer count; it needs a clean adjacent ground and local decoupling, which
one plane layer provides.

Current 2-layer state has no adjacent plane at all: return current for these nets
would snake through neighbouring traces and pour copper into the analogue FE.
That is the electrical reason 2 layers is not viable — not "speed".

### 2.5 Analogue/digital return separation — already decided, one plane suffices

`system_schematic.md:403-407` is explicit: star ground at the adapter input;
driver-zone power ground and receiver-zone analogue ground are **separate plane
regions joined at one point under the power entry, not under the ADC**; within the
receiver zone, analogue ground under INA163/ADA4940/ADC and digital ground under
ADC IOVDD/DOUT join at the ADC AGND/DGND pins. `power_tree_v2.md:386-389` reinforces
it: keep switching return currents out of the receiver ground.

Because the netlist has a single `GND` net (444 pins), this is a **split pour on one
GND layer**, not multiple ground nets. Two moats and two bridges on L2 implement it.
The moat must sit *between* zones, never under the DAC SPI or ADC lanes, and L2 must
stay solid beneath U4 and U1. That is a placement rule, not a layer-count driver.

**Implementation question (not a decision gap):** the repo specifies "separate
planes" but no bridge width or net-tie footprint. Until layout defines them, treat
the neck as ≥ 5 mm of copper at the star, and verify no high-speed trace crosses a
moat. This does not change the tier.

### 2.6 Thermal — real, but handled by copper area and airflow

Eight LMH6321 output stages dissipate roughly **12–16 W** at 250 mA
(`driver_power_requirements.md:246-247`); the old discrete design was ~30 W with a
3 kg heatsink (`driver_power_requirements.md:83-88`). The enclosure has a fan with
filter (`system_schematic.md:416-417`) and the driver zone is ~180 cm²
(`driver_power_requirements.md:25`). Two inner copper planes spread heat; extra
layers add only marginal spreading once the fan is present. Thermal soak is the
acceptance test (`driver_power_requirements.md:287`), not an extra layer.

### 2.7 EMC / ICNIRP — enclosure and shielding, not layer count

The board sits inside the 400 × 300 × 150 mm aluminium box with an internal
partition and an on-board shield can between driver/DC-DC and receiver/FPGA
(`system_schematic.md:408-419`). The ICNIRP ≤27 µT field limit is set by coil
current and the guard geometry, not by PCB stackup. The FG coil pairs are twisted
and the pen shield terminates 360° at the FE end (`system_schematic.md:412-415`).
A solid GND layer under the FE is useful; a sixth layer is not.

### 2.8 Mechanical / assembly

1.6 mm thickness, 250 × 200 mm outline, 17 mm BGA body, ENIG finish, one board.
No board-size or aspect-ratio exception: 0.20 mm vias at 8:1 and 0.25 mm at 6.4:1
are ordinary. `Edge.Cuts` does not exist yet and must be drawn before any quote.
Assembly is one-sided placement of the BGA and FE on the top; B.Cu is available
for low parts and escape, not for a second population.

---

## 3. The four candidate stacks

All use FR4, 1.6 mm, 1 oz outer / 0.5–1 oz inner, ENIG. Geometry common to every
tier: signal 0.15/0.15 mm minimum under the BGA, 0.20/0.20 mm elsewhere; via
0.20/0.45 mm (use 0.25/0.50 mm if OSH Park fabs it); copper-to-edge ≥ 0.5 mm
(already in `brd-01.kicad_pro:145`); drill aspect 8:1 or 6.4:1.

### 3.1 4 layers — `SIG / GND / PWR / SIG` **(recommended)**

| Layer | Assignment | Detail |
|---|---|---|
| L1 F.Cu | Signal, components | All high-speed: DAC SCLK/CS/SDI, ADC DCLK/DOUT×4/MCLK/DRDY, XO; over unbroken L2. Dogbone escape for 48 IO. |
| L2 In1.Cu | **GND (solid)** | Split into driver-power / receiver-FPGA regions per §2.5; bridged once at power entry, once at ADC AGND/DGND. No moat under U4 or U1. |
| L3 In2.Cu | **PWR islands** | +3.3V ×2, +5VA, +12VA, −12VA, +5V_EXC, +6V, +1V0_FPGA, +1V8_FPGA, +15V_FUSED, +15V → 11–13 islands. |
| L4 B.Cu | Signal | 37 interior-signal exits, low-speed/host/FG/pen connector routes, thermal copper under LMH6321. **No high-speed here** — L3 is not a continuous reference. |

**Where the analog ground lives:** on L2, as the receiver-region polygon, joined to
the driver-region polygon only at the star under the power entry and to the ADC
digital sub-region at the ADC pins.

**Constraint removed vs 2 layers:** continuous return plane for all fast nets
(§2.4), a place for 11 rails (§2.3), BGA escape on two signal layers (§2.2), heat
spreading (§2.6). **Residual:** any high-speed net forced onto L4 loses its GND
reference; manage by placement.

### 3.2 6 layers — `SIG / GND / SIG / PWR / GND / SIG`

| Layer | Assignment | Detail |
|---|---|---|
| L1 | Signal (top components) | same as 4L |
| L2 | GND (solid, split per §2.5) | same as 4L |
| L3 | Signal (stripline between L2/L4) | optional high-speed stripline; return shared with L2/L4 |
| L4 | PWR islands | same 11–13 islands as 4L L3 |
| L5 | GND (solid) | gives L6 a real reference |
| L6 | Signal (bottom) | escape + low-speed; high-speed allowed because L5 is solid |

**Where analog ground lives:** L2 receiver region; L5 may be a second solid ground
but must not create a second star path that bypasses the §2.5 bridge — tie L2/L5
with stitching vias only in the receiver/FPGA region, not across the driver moat.

**Constraint removed vs 4L:** bottom-layer high-speed gets a solid GND reference
(L5), and one extra stripline channel pair becomes available. That is the *only*
new constraint removed. Nothing in §2 requires high-speed on the bottom layer.

### 3.3 8 layers — realistic `SIG / GND / SIG / PWR / GND / PWR / GND / SIG`

The realistic 8-layer variant here is **4 signal + 2 GND + 2 PWR**:
`SIG / GND / SIG / PWR / GND / SIG / PWR / SIG`. A "6 signal + 2 plane" stack is
possible but gives up the return planes this board needs, so it is not considered.

| Layer | Assignment |
|---|---|
| L1 | Signal (top components) |
| L2 | GND solid (split per §2.5) |
| L3 | Signal stripline |
| L4 | PWR islands — analogue rails (+5VA, ±12VA, +5V_EXC) |
| L5 | GND solid |
| L6 | Signal stripline |
| L7 | PWR islands — digital/FPGA rails (+3.3V, +1V0, +1V8, +6V) |
| L8 | Signal (bottom) |

**Constraint removed vs 6L:** analogue and digital rails get *separate plane layers*
(useful if `power_tree_v2.md:386-389` coupling were unmanageable on one plane), and
two more stripline channels appear. **Nothing on this schematic requires either.**

### 3.4 10 layers — `SIG / GND / SIG / PWR / GND / SIG / SIG / GND / PWR / SIG`

| Layer | Assignment |
|---|---|
| L1 / L10 | Signal, outer |
| L2 / L8 | GND (L2 split per §2.5) |
| L3 / L6 / L7 | Signal stripline |
| L4 | PWR — analogue islands |
| L5 | PWR — thin dielectric to L4 for embedded capacitance (option), or digital islands |
| L9 | PWR — digital islands |

**Constraint removed vs 8L:** one closely coupled PWR/GND pair (embedded decoupling
for the 1.024 MHz buck and 49.152 MHz SPI) and a dedicated analogue plane, plus two
more routing layers. JLCPCB accepts >10 layers only after stackup review
(`jlcpcb.com/capabilities/pcb-capabilities`). **No embedded-capacitance requirement
exists in the repo; decision #26 explicitly removed DDR3 and its 6-layer stack.**

---

## 4. Gap analysis — what each step actually buys

| Step | New layers | Named constraint removed | Real on BRD-01? | Verdict |
|---|---|---|---|---|
| 2 → 4 | +1 GND, +1 PWR | Missing adjacent return plane for 49.152 MHz SPI / 32.768 MHz MCLK; no home for 11 rails | **Yes** — §2.3, §2.4, §2.5 | Mandatory minimum |
| 4 → 6 | +1 signal, +1 GND | High-speed forced to B.Cu lacks a solid reference; need stripline channels | **No** — all fast nets fit on L1; 375 nets on 500 cm² | Optional, no named constraint |
| 6 → 8 | +1 signal, +1 PWR (+reassign GND) | Analogue and digital rails cannot coexist on one PWR layer; need 4 signal layers | **No** — 11–13 islands fit on one layer; 2 signal layers give ~200 escape channels for 37 exits | Not needed |
| 8 → 10 | +1 signal, +1 PWR | Need embedded capacitance / a third stripline pair / DDR3-class routing | **No** — #26 removed DDR3; no serial links, no HDI | No case |

**What 8 layers would buy that this board does not need:** a second PWR plane for
rail segregation, two extra stripline channels, and one more routing layer.
**What 10 layers would buy that this board does not need:** a closely coupled
embedded-capacitance pair, a third stripline pair, and a separate analogue plane.
The three reasons fabs see 8/10-layer boards — DDR3, high-speed serial, HDI — are
all absent by decision #26 and by the netlist (no DDR3 nets, no differential
serial pairs).

---

## 5. Cost and lead time (5-off, 250 × 200 mm, 1.6 mm, ENIG, impedance requested)

All web figures below were read **2026-11-28**. No screenshots or PDFs were
downloaded or committed; URLs and page numbers/date are the whole record.

| Tier | OSH Park (published) | PCBWay (published / estimate) | JLCPCB (estimate) |
|---|---|---|---|
| 4L | **$775 per set of 3** = **$1,550 for 2 sets (6 pcs)** — $10/in² × 77.5 in²; ENIG, 1.6 mm, FR408HR included; 9–14 calendar days | 150×100 mm fixed product **US $116**; scaled 3.33× → **UNVERIFIED (estimate) ≈ $390** for 5-off. 5 days standard / 48 h urgent | **UNVERIFIED (estimate) $250–450** for 5-off. 2–5 days applies only to ≤100×100 mm |
| 6L | **$1,162.50 per set of 3** = **$2,325 for 2 sets (6 pcs)** — $15/in² × 77.5 in²; 12–21 calendar days | 150×100 mm fixed product **US $282**; scaled 3.33× → **UNVERIFIED (estimate) ≈ $940** for 5-off. 7 days standard / 72 h urgent | **UNVERIFIED (estimate) $450–800**. 6–7 days applies only to ≤100×100 mm |
| 8L | **Not offered** (service list ends at 6 layers) | no fixed published price; **UNVERIFIED (estimate) $1,200–1,800**. 7 days / 72 h urgent | **UNVERIFIED (estimate) $900–1,500**. lead time UNVERIFIED |
| 10L | **Not offered** | no fixed published price; **UNVERIFIED (estimate) $1,800–2,800**. 10 days / 96 h urgent | **UNVERIFIED (estimate) $1,500–2,500**. lead time UNVERIFIED |

**Sources**

- OSH Park services and per-square-inch rates: `https://docs.oshpark.com/services/`
  (read 2026-11-28). 4L detail, stackup (FR408HR, 1.6 mm, ENIG, max board
  16 × 22 in = 406 × 559 mm, min drill 0.254 mm):
  `https://docs.oshpark.com/services/four-layer/` (read 2026-11-28). 6L rate:
  same services page. 8/10 layers absent from the published service list.
  OSH Park bills in multiples of three, so "5-off" means buying six boards.
- PCBWay fixed-size products: `https://www.pcbway.com/pcb_prototype/4_Layer_pcb/150x100mm.html`
  and `https://www.pcbway.com/pcb_prototype/6_Layer_pcb/150x100mm.html`
  (read 2026-11-28; pages state "Price: US $116.00" / "US $282.00" and label the
  unit ambiguously, so a live quote is required). Lead-time matrix:
  `https://www.pcbway.com/quickturn-pcb-fabrication.html` (read 2026-11-28):
  4L <1 m² = 5 days, 6–8L = 7 days, 10L = 10 days; urgent 48/72/96 h. Our 5-off
  order is 0.25 m² total, inside the <1 m² bracket. Shipping, duty and any ENIG
  area surcharge are excluded.
- JLCPCB capabilities: `https://jlcpcb.com/capabilities/pcb-capabilities`
  (read 2026-11-28): 1–32 layers, controlled impedance on even layers ≥4 at ±10 %,
  ENIG supported, max FR4 4L 663 × 593 mm / 6L+ 656 × 586 mm — so 250 × 200 mm is
  within limits. Production-time table:
  `https://jlcpcb.com/help/article/pcb-fabrication-services-and-production-time`
  (last updated 2026-11-10, read 2026-11-28): 4L 2–5 days, 6L 6–7 days, both only
  for ≤100 × 100 mm HASL boards. The quote calculator at
  `https://cart.jlcpcb.com/quote` is JavaScript-driven and no authenticated API
  key is available here, so **all JLCPCB price figures are UNVERIFIED (estimate)**.

Cost is not a deciding factor between 4 and 6 layers for 5-off (a few hundred
dollars against a ≤C$1000/pair materials target), but 8/10 roughly double it and
add a week. The decision should be made on constraints, which is what §2–4 do.

---

## 6. Recommendation

**Use 4 layers: `SIG / GND / PWR / SIG`.** Write the stackup before routing so that
L2 is genuinely solid under U4/U1 and the §2.5 moats are placed between zones.

**The single deciding constraint** is the *return path*, not routing density and
not the BGA: the 49.152 MHz SPI and 32.768 MHz MCLK need a continuous adjacent
ground plane, and the split analogue/digital return scheme in
`system_schematic.md:403-407` needs a dedicated GND layer. One extra PWR layer then
houses the 11 named rails. These two planes are exactly the 4-layer delta over the
current 2-layer board. Decision #26 independently says the 6-layer board belonged to
the discarded PS/DDR3 architecture (`decisions_log.md:42`,
`fpga_integration_options.md:31`), which removes the usual rationale for tier 2.

**Risks that would make 4 layers wrong**

1. Placement forces any of the ~9 fast nets onto L4; L3 is islanded PWR, so the
   return is broken. Mitigation: keep DAC/ADC and the FPGA on L1; if a bottom-side
   part is unavoidable, give that net a local L3 GND island stitched to L2.
2. The L2 moats cut under a fast trace. Mitigation: draw the moats first, run a
   "no net crosses split plane" DRC check, and move the star bridge if needed.
3. PWR islands need more than ~20 short jumper routes on signal layers. Mitigation:
   regroup rails by zone; this has not been measured because layout has not started.
4. Chosen fab rejects 0.20 mm drills at 8:1. Mitigation: specify 0.25/0.50 mm
   vias (6.4:1) — OSH Park's minimum drill is 0.254 mm.

**Escalation triggers (specific)**

- **4 → 6** only if post-placement DRC shows a fast net that cannot stay on L1 over
  unbroken L2, *or* the 11 rails cannot be placed on one PWR layer without >~20
  signal-layer jumpers. Add L3 signal + L5 GND as in §3.2.
- **6 → 8** only if a second ADC or a genuinely separate analogue PWR plane is
  added by contract change, or FPGA package/IO count grows beyond this survey's
  fixed 256-ball part. Neither is on the roadmap.
- **8 → 10** only if embedded capacitance becomes a written requirement or an
  interface above ~100 MHz is added. Both currently contradict decision #26.

**Open question with a layer-count consequence:** none. Ground split/unified is
settled at `system_schematic.md:403-407` (split pours, one-point joins); the only
unsettled detail is bridge width, which does not change the tier. If a future
contract change *replaces* the star with a single uninterrupted ground, L2 simply
becomes a solid pour — 4 layers still works.

---

## 7. What was deliberately not done

- No FPGA package/vendor change, no DDR3, no HDI, no blind/buried vias.
- No controlled-impedance stackup fee was specified as a requirement; §2.4 shows
  source termination and a solid plane are sufficient. If the team wants 50 Ω
  anyway, it is a net-class/dielectric-thickness choice inside the same 4 layers.
- No fab quote was committed as a file; only URLs, dates and estimates appear here.
- No KiCad file was edited. A throwaway 4-layer copy was saved under `/tmp` only to
  confirm where KiCad stores the stackup.

---

## 8. Required follow-ups (owners, not done by this study)

1. **`hardware/brd-01/kicad/brd-01.kicad_pcb` project settings:** change the board
   from 2 to 4 copper layers via Board Setup → Layers (this adds In1.Cu/In2.Cu to
   the `(layers …)` block at lines 10–12); fill Board Setup → Stackup Editor so a
   `(stackup …)` block appears under `(setup …)`, with four FR4 layers summing to
   1.6 mm; name In1.Cu = GND and In2.Cu = PWR in the layer names; add design rules
   for 0.15/0.15 mm BGA escape, 0.20/0.20 mm general, 0.20/0.45 mm vias (or
   0.25/0.50 mm), and keep the existing 0.5 mm copper-to-edge clearance
   (`hardware/brd-01/kicad/brd-01.kicad_pro:145`). Draw `Edge.Cuts` — there is none.
2. **`docs/phase2/system_schematic.md:448`:** tick the "4-layer stackup" checkbox
   once the stackup editor above is filled (not just when the layer count is set).
3. **`contract/decisions_log.md:41` row #25:** if 4 layers is retained, no change is
   needed, but the locked wording "zones of one 4-layer board" should be recorded
   as *derived by this study*, not assumed. If 6+ is ever chosen, open a
   `contract-change` issue (old text/new text/reason/impact/gates), bump
   `contract/VERSION`, add `CHANGELOG.md` and a decision row, get two approvals,
   tag and sync the arm repo (`contract/README.md:36-51`).
4. **ICD check:** no ICD currently states a layer count. `contract/icd/adc_fpga.md:3,21`
   and `contract/icd/dac_fpga.md:4,49` specify on-board nets and arm-only STOP;
   `contract/icd/power.md:20,34` specifies rails and grounding. Confirm at the next
   contract review that none of them acquires a stackup assumption when those
   stubs are frozen.
5. **Fabrication release:** update `hardware/brd-01/fab/README.md:11` with the
   chosen stackup, fab house, date and DRC result in the released zip README.

---

## 9. Source map

**Repo (file:line):** `contract/README.md:36-51`; `contract/decisions_log.md:41,42,45,46`;
`contract/system_contract.md:39,43`; `contract/icd/adc_fpga.md:3,21`;
`contract/icd/dac_fpga.md:4,49`; `contract/icd/power.md:20,34`;
`docs/phase2/system_schematic.md:17,37,369-379,403-419,448,451-454`;
`docs/phase2/power_tree_v2.md:386-389,473-480`;
`docs/phase2/adc_interface_closure.md:16-20`;
`docs/phase2/brd01_value_justification.md:196`;
`docs/phase2/driver_power_requirements.md:25,83-88,246-247,287`;
`docs/phase2/fpga_integration_options.md:31`;
`hardware/AGENTS.md:13-16,29-35`; `hardware/brd-01/kicad/brd-01.kicad_pcb:6,10-12`;
`hardware/brd-01/kicad/brd-01.kicad_pro:145`; `hardware/brd-01/fab/README.md:11`.

**Web (all read 2026-11-28):** URLs and exact pages are listed in §5. Derived
numbers (area, dogbone clearances, exit-channel count, delays, island count,
per-square-inch prices) are computed in §1–5 from those sources.
