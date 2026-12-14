# Batch wiring a KiCad schematic

Use the helper to inspect exact pin positions and the router to add a reviewed
set of connections. Close the sheet in KiCad before writing. The router edits
one file, so a change to a shared child applies to every sheet instance.

```sh
python3 tools/kicad_sch_helper.py pins "$sheet" --refs U4
python3 tools/kicad_sch_helper.py list "$sheet" --bbox 0,0,100,100
python3 tools/kicad_wire.py "$sheet" "$plan"
python3 tools/kicad_wire.py "$sheet" "$plan" --apply
python3 tools/kicad_sch_helper.py audit "$sheet"
python3 tools/test_kicad_wire.py
```

Set `sheet` to the target schematic path and `plan` to a JSON file. The first
router call previews counts. With `--apply`, the router replaces the file only
after the whole batch passes and it checks the result by parsing it again.
Replaying a completed batch leaves the file unchanged.

For example, suppose R1 pin 2 is at (12.7, 12.7), U1 unit 2 pin 8 at
(25.4, 12.7), and TP1 pin 1 at (19.05, 25.4). This plan builds the horizontal
trunk, then splits it for the test point. It repeats both routes on a second
set of symbols 38.1 mm lower.

```json
{
  "routes": [
    ["R1.2", "U1:2.8"],
    ["TP1.1", {"tap": [19.05, 12.7]}]
  ],
  "copies": [
    {"refs": {"R1": "R2", "U1:2": "U2:2", "TP1": "TP2"}, "offset": [0, 38.1]}
  ]
}
```

- Each route begins and ends at a pin, a label by UUID (`label:UUID`), or an
  explicit tap on an existing or earlier wire. Use `@CH0.DAC_IN` for a sheet
  pin. Pin references follow the displayed Reference property in the file.
- Insert absolute intermediate points for bends, for example
  `["R1.2", [12.7, 25.4], "TP1.1"]`. Every segment must be horizontal or
  vertical on the 1.27 mm grid. Use separate routes to connect through a label.
- Omit `copies` for a single group. Offsets translate bends and taps. Pins
  resolve from actual placements. Unmapped references stay unchanged.
  Repetition creates wiring only. It leaves symbol positions untouched.
- The router rejects ambiguous anchors, unmarked contacts, crossings, partial
  overlaps, conflicting local net names and no-connect markers. Sheets with
  buses or diagonal wires are unsupported. A branch adds a junction at a
  three-way connection. Split wires keep the original UUID on one piece.
- Review the diff and export the full project netlist with KiCad after editing.
  The local checks cannot verify remote sheet connectivity, circuit intent,
  visual clearance through symbol bodies or text, or electrical rules.
  Run ERC on the project and inspect the affected sheets.
