# BRD-01 symbol audit • 2026-12-14

**Hold fabrication.** The saved schematic and PCB describe different revisions. The placed IC symbols have no confirmed pin-number swaps, but the board still implements a different converter at U203. The schematic and project library now include the corrections below. The saved PCB is unchanged.

[Pin-by-pin results](symbol-audit.csv) cover 1,055 pins on 87 references across 30 distinct KiCad symbols. These include 65 IC/module references (22 symbols, 972 pins), every connector, Y501, L201 and both USB protection arrays. Ordinary R/L/C, single diodes, fuses, test points, power markers and unused library entries are excluded. The two obsolete board parts at U203 and U401 were checked separately.

## Resolve before board update and release

1. **U203** uses the [TRACO dual-output pinout](https://www.tracopower.com/products/tmr6wi.pdf) in the BOM and schematic. The board still has the [Murata MGJ2](https://pim.murata.com/asset/pim4/isolatedGateDrivePower/KDC_MGJ2_PDF_ISOLATEDGATEDRIVEPOWER?lastModifiedDatetime=20250826174324) value and footprint. Its pad functions agree with the old part. Use the assigned TRACO SIP footprint, verify the legacy path in [PCB reference review](pcb-reference-review.csv), then check pin 1 orientation, both fuses and all seven connections. Never substitute the TRACO on the present pads.

| Pin | TRACO schematic | Murata PCB |
|---|---|---|
| 1 | −VIN, GND | +VIN, +15V_FUSED |
| 2 | +VIN, downstream of F202 | −VIN, GND |
| 3 | Remote, open enables output | Absent |
| 5 | NC, open | −15V |
| 6 | +15V | Common, GND |
| 7 | Common, GND | +15V |
| 8 | −15V | Absent |

2. **U401** is ADR4540BRZ on the schematic and ADR434BRZ on the board. The old DNC/TRIM/COMP labels on pads 1/5/7 become NIC/NIC/NIC. Pin 8 remains DNC. U401.2 and U402.5 are on +12VA on the board versus +5VA on the schematic. U409 and U410 are missing from the PCB. U404.4 is grounded on the board but goes to the input network on the schematic.
3. **D601.2** is GND on the board and USB_DM on the schematic. J612.A7/B7 remain on USB_DM on the board, so the array misses D− protection. This observation alone does not indicate a grounded USB data bus.
4. **U702, U802, U902, U1002, U1102, U1202, U1302, U1402** have pin 5 on +12VA on the PCB versus +15V in the schematic. **U503 K7/K8** are individually open on the PCB and joined in the schematic. **U207.5/8/9 and U206/U208/U209.10–12** carry the old +6V board name versus +6V23. Verify the divider and rail after synchronization. Net names alone cannot establish voltage or connectivity.

## Verification after correction

KiCad 10.0.8 ERC reports zero errors and zero warnings with the project settings. Moving #FLG0800 from the redundant +6V23 branch to L202.2 identifies the filtered input feeding U201.13/15/16 as driven. U207.8 remains the driver upstream. Both previous power errors cleared.

All 671 values and footprint assignments, 2,196 component pin connections and 595 net groups were preserved. Only eight generated names for unconnected EF pins changed. The [pin register](pin-register.csv) reflects the saved schematic. The project library and cached definitions agree for all six edited symbols.

## Power pin review

All 146 pins on U201–U209 were compared with the package views and pin tables linked in the CSV. The assigned library footprints have the expected electrical pad numbers, including the TRACO footprint absent from the board.

| References | Datasheet check | Finding |
|---|---|---|
| U201, U204 | TPS7A4701 RGW Table 4-1 | 1/20 OUT, 3 SENSE/FB tied to OUT, 15/16 IN, 7 and EP21 grounded. Pins 6 and 10 add 3.2 V and 0.4 V to 1.4 V. Other programming inputs are open. |
| U202 | LT3045-1 DD top view | 3 VIOC, 4 EN/UV, 5 PG, 6 ILIM, 7 PGFB, 8 SET. Exposed pad 13 goes to GND. |
| U203 | TMR 6-2423WI dual | Correct in schematic. Pin 4 absent by design. See blocking board difference above. |
| U205 | LT3093 MSE top view | 3 EN/UV, 4 PG, 5 PGFB, 6 ILIM, 7 VIOC, 8 SET. Exposed pad 13 goes to IN (−15V). Both LT devices use 9 GND, 10 OUTS, 11/12 OUT and tie unused PGFB to IN. |
| U206, U208, U209 | TPS62130A RGT Table 6-1 | The local TPS62130ARGTR symbol separately exposes **6 AGND, 10 AVIN, 11/12 PVIN, 15/16 PGND, 17 exposed pad**. All three inputs share +6V23. Both ground groups and pad 17 share GND as required. Pins 1–3 share SW. |
| U207 | TPSM63604 RDL Table 6-1 | 1/16 VIN, 5 VLDOIN tied to output, 6/11 AGND, 8/9 VOUT, 10 FB, 12 RT, 13 PG, 14 EN/SYNC, 17–20 PGND. Grounding NC 15 is expressly permitted. SW 2, CBOOT 3, RBOOT 4 and VCC 7 are open. SW and VCC now use output and power output types respectively. Observe the datasheet load restrictions. |

## Other label and polarity findings

- **U403 AD7768-4** Figure 11 shows overbars on 36 SYNC_IN, 38 SYNC_OUT and the PIN portion of 57 PIN/SPI. The corrected symbol includes all three marks. Pin 57 high selects SPI. Preserve the sync pulse and rising-edge timing when interpreting the marks. Pin 29 DRDY carries an overbar in the drawing and a falling edge begins data output. Table 10 permits pin 20 open with FORMAT0 low as wired. Pin 55 is DGND on the four-channel device.
- **U701 through U1401 in steps of 100** now show active-low LP on pin 1. High selects high-speed operation. Pin 9 already shows active-low EN. Grounded NC pins 3/5/10/12/14 follow the LTC1563-2 recommendation.
- **U703 through U1403 in steps of 100** now show active-low EF on pin 1. Pin 5 uses TI’s GND label and remains connected to BUFFER_VMID per LMH6321 Figure 6-6. Pin 4 and the tab are V−. This bias node is distinct from board ground.
- **U301/U304/U308/U310** use the local SN74LVC2G07DBVR symbol with named logic pins. The gate units correctly pair 1→6 and 3→4. TI names them 1A→1Y and 2A→2Y. Outputs are open drain.
- **U503** matches all 256 ball IDs and functions in the [AMD FTG256 table](https://download.amd.com/adaptive-socs-and-fpgas/developer/adaptive-socs-and-fpgas/package-pinout-files/a7packages/xc7a35tftg256pkg.txt). J501 follows [DS593 Table 6](https://docs.amd.com/api/khub/documents/TI9ts12CeuAeBtQpR7HWBw/content) in JTAG mode. PGND 13 is a cable control signal.
- **J609/J613** have three contacts plus a modeled shell. The [IO Audio sheet](https://ioaudiotech.com/datasheet/IO-TXLR3-M-PS-1.pdf) specifies three solder contacts and a brass shell but gives no numbered terminal view or separate shell solder lug. Verify the 1/shield, 2/positive, 3/negative assignment and chassis bond by continuity on the physical harness. J609/J610/J613/J614 are off-board. J616 MP pads are mechanical.
- **J201** graphics represent center 1, sleeve 2 and switch 3. **L201** windings are 1–4 and 2–3. Other two-contact connectors use board-defined signal names. The manufacturer drawings establish contact counts and numbering, not harness polarity.

## How to read the evidence

The CSV is a snapshot from a fresh KiCad XML netlist, compared to package-specific pin roles, the project symbol library, assigned footprint pad IDs and saved PCB pad metadata by reference and pin. Datasheet roles use normalized spelling and KiCad overbar notation. The source column links the manufacturer files. Local PDF checksums were checked against [the source register](../../../docs/reference/brd01-sources.csv). The AMD ball file and cable manual were read separately.

The updated **Symbol result** column has 1,028 matches, 12 equivalent aliases, six harness conventions, four winding endpoints, three graphical jack contacts and two unverified shell connections. Alias includes abbreviated names and exposed-pad descriptions. Match refers to the schematic role only. PCB function suffixes such as _15 come from KiCad. Generated net names can retain old references. Check terminal membership before treating a name change as rewiring. This audit covers pin identity and selected net discrepancies. It does not certify land dimensions, routed copper, supply margins, programmable modes or fabrication readiness.
