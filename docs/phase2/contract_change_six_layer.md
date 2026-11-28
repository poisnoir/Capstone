# Draft `contract-change` issue — BRD-01 is a 6-layer board, not 4

> **Prepared 2026-11-28; not published.** No `contract-change` issue, PR, tag or
> arm-repo sync has been created by this stream. The decision is recorded as #36 in
> `contract/decisions_log.md` and #25's layer phrase is amended; `contract/VERSION`
> stays 1.1.5 and `contract/CHANGELOG.md` is untouched until the two approvals are
> obtained (`AGENTS.md`, `contract/README.md`). This draft keeps the analysis and
> approval checklist for the owner to file.

**Title:** `contract-change`: BRD-01 layer count = 6 (not 4); one-board decision and zone list unchanged

## 1. What changes and why

**Decision (2026-11-28):** BRD-01 is built as a **6-layer** board with stack
`SIG / GND / SIG / PWR / GND / SIG`. This supersedes **only** the layer-count
phrase in decision #25 ("zones of one 4-layer board"). The one-board decision,
the zone list (power entry/arm STOP, FPGA + clock, excitation, receiver, FG/pen
connectors), FG-01 and the pen remaining passive, and #30's arm-only STOP are
**not** reopened. The layer count is recorded as `decisions_log.md` #36.

**Evidence** — the layer-count study (`stackup_and_layer_count.md`, branch
`docs/stackup-study`, not merged into this branch) re-verified the design from
the netlist and the PCB: **604 nets / 2153 pins / 639 components**, **10–11**
supply islands, and the FPGA's **49 signal balls + 68 P/G balls**. Four layers
is feasible on paper: 37 interior signal exits occupy 37 of the 60 available
FTG256 perimeter channels (**62 % occupancy**). But the bottom-layer 0.20 mm
track in the 0.50 mm inter-via gap is an **exact fit with zero fabrication
margin**, and any fast net forced to the bottom loses its solid GND reference.
Six layers adds one signal layer and one GND layer, removing the exact-fit
escape risk and giving bottom-side signals a reference plane.

**The cost delta is explicitly not the reason.** The study puts the 5-off 4→6
delta at a few hundred dollars (OSH Park: $775 vs $1,162.50 per set of three)
and states that cost does not decide the tier. The owner chose 6 layers on
2026-11-28 to **buy fabrication margin and avoid a layout/fab respin on the
demo schedule**. The study's own recommendation was 4 layers with 6 as the
documented fallback; this change overrides that recommendation at owner level,
not the study's arithmetic.

## 2. Superseded rows

| Decision | Current text | Superseded part |
|---|---|---|
| #25 | "zones of one 4-layer board, not separate boards" | Layer count only → 6 layers; the one-board intent and zone list stand. Status now points to #36. |
| #26 | "Dropping the PS removes DDR3, the 6-layer stack, PMIC sequencing" | Historical rationale for why the PS/DDR3 stack disappeared. Not edited: #36 states that D's 6 layers are for FTG256 escape, not a return of DDR3. |
| New #36 | 2026-11-28: BRD-01 = 6 layers, `SIG / GND / SIG / PWR / GND / SIG` | Adds the decision; supersedes #25's layer count only. |

No `SC-xx` row and no ICD states a layer count, so `system_contract.md` and
`contract/icd/` need no contract edit.

## 3. Before / after — what is and is not changing

| Item | Before | After |
|---|---|---|
| Board count | One electronics board, BRD-01 | Unchanged |
| Zones | Power entry/arm STOP, FPGA + clock, excitation, receiver, connectors | Unchanged |
| FG-01 / pen | Separate passive coil PCB / passive pen | Unchanged |
| Layer count | 4 (`SIG / GND / PWR / SIG`) | **6 (`SIG / GND / SIG / PWR / GND / SIG`)** |
| Rationale for layers | PS/DDR3 6-layer stack discarded with option D (#26) | Escape margin, not DDR3 (#36) |
| STOP scope | Arm motion only, field and pose continue (#30) | Unchanged |

## 4. Evidence and pre-flight gates

Reproduce from the branch root:

```bash
python3 tools/check_doc_paths.py
python3 tools/check_references.py
python3 tools/contract_ci.py check
```

Results after all edits on this branch (exit 0 each):

- `check_doc_paths.py`: `checked: 678 paths`, `external/local-only: 19`,
  `all internal paths resolve`.
- `check_references.py`: `external refs: 18`, `manifest entries: 14`,
  `all external references are covered`.
- `contract_ci.py check`: `contract 1.1.5: 18 SC rows, 35 decisions, ICDs OK`.

The layer-count study itself was not merged into this branch; its numbers are
quoted from the branch `docs/stackup-study` as the decision's source. No schematic
or PCB file was edited by this stream.

## 5. Approval path — exact from `contract/README.md` §"Change process"

1. Open a `contract-change` issue naming the affected decision ID (#25, adding
   #36), the old text ("4-layer"), the new text ("6-layer"), the reason
   (BGA-escape margin / respin schedule), the impact (one-board design, no ICD
   or SC change) and the gates to re-run (the three checks above).
2. Open a PR that changes `contract/` **and** bumps `contract/VERSION`, adds a
   `contract/CHANGELOG.md` entry, adds the `decisions_log.md` row (done here as
   #36), and puts `Contract-Change: yes` in the PR body.
3. Obtain **two approvals**: the interface owner on each side + the contract
   owner (`AGENTS.md`: interface owner + integrator).
4. Merge. CI tags `contract-vX.Y.Z` and publishes the zip/json plus the rolling
   `contract-latest` release.
5. Sync the arm repo (`contract-sync` or the sync PR), update the pinned issue,
   and tell affected teams which gates to re-run.

**Not done in this stream, by design:** the version bump and the changelog entry
in step 2 and the tag in step 4. `AGENTS.md` places the bump/changelog/tag after
the two approvals; they are the owner's next action, not part of this prepared
change. CI's `contract-guard` will require them on the published PR.

## 6. Downstream edits applied in this prepared change

- `contract/decisions_log.md` — #25 layer phrase and status pointer; new #36 row.
- `docs/phase2/system_schematic.md` — board table, block diagram, EDA checklist.
- `hardware/brd-01/README.md`, `hardware/README.md` — board/fixed-decision text.
- `docs/phase2/design_order.md`, `docs/phase2/schematic_review_prompt.md` — one-board
  and review-dispatch statements.
- `docs/phase2/fpga_integration_options.md` — option D row and closing statement,
  with the trade-study history kept coherent.
- `AGENTS.md` — architecture handoff statement.

## 7. Historical records deliberately not rewritten

The original wording stays; each file gets a one-line forward pointer instead:

- `docs/phase2/estop_scope_change.md` — historical #25 quote (line 211).
- `docs/phase2/contract_change_estop_draft.md` — historical #25 quote (line 42).
- `docs/phase2/system_flowchart.md` — Rev A historical decision list (line 5).
- `docs/handoff/system-flowchart-handoff.md` — historical handoff status and notes
  (lines 4, 202, 272, 277).

`docs/phase2/brd01_full_board_deepseek_handoff.md` line 54's "4-layer PCB"
refers to an LMH6321 datasheet `θ_JA` calculation condition, not to BRD-01's
layer decision; it is left untouched.

## 8. Still open

- The KiCad PCB is still 2 copper layers with 0 tracks, 0 vias and no `Edge.Cuts`.
  Setting 6 layers, the stackup block, the `BGA` netclass and fab drill rules is
  a hardware-stream task, not part of this contract change.
- The study's schematic capture short (FPGA M1/M2, DAC CS/SCLK) must be fixed
  before routing; it is independent of the layer count.
- Contract release: two approvals, version bump, changelog entry, tag, zip/json
  publication and arm-repo sync remain with the owner.
