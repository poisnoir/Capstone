# BRD-01 digital and connector review

References use the current [KiCad annotation map](../../hardware/brd-01/kicad/reference-map.csv). The checks below compare pin groups in the hierarchical XML export with component documentation. PCB placement, programming and measured signal integrity remain open.

## Host link and ESD

**D601.2 must join USB_DM.** It previously went to GND, leaving the negative data line without the intended shunt. The data line itself still connected J612 to U501, so continuity and ERC alone missed the defect. The corrected pin assignment follows [TI TPD2EUSB30, Fig. 5-1, p. 3](https://www.ti.com/lit/ds/symlink/tpd2eusb30.pdf) and the [GCT USB4110 drawing, contact table](https://gct.co/files/drawings/usb4110.pdf).

| J612 contacts | Protected node | Destination |
|---|---|---|
| A6, B6 | USB_DP, D601.1 | R502 27 Ω → U501.8, C502 47 pF to GND |
| A7, B7 | USB_DM, D601.2 | R501 27 Ω → U501.9, C501 47 pF to GND |
| A5 and B5 separately | CC1 D602.1 and CC2 D602.2 | Separate 5.1 kΩ sink resistors R602 and R601 to GND |
| A4, A9, B4, B9 | USB_VBUS | R503 4.7 kΩ → CBUS2, R505 10 kΩ to GND |
| A1, A12, B1, B12 | GND | Both ESD arrays pin 3 |
| A8, B8 | SBU | Open for USB 2.0 |

Place both arrays by the connector with short ground vias. Keep VBUS separate from board power. The shell joins CHASSIS, coupled to GND by R603 (1 MΩ) in parallel with C601 (1 nF). Check the assembled panel for unintended DC bonding.

**U501 FT231XQ** uses the 3.3 V self-powered connection. Pin 10 (3V3OUT) becomes an input here and must share +3.3V with VCC 12. VCCIO 20 and RESET# 11 are high. Grounds 3, 13 and exposed pad 21 are low. TXD 17 → U503 P1 and RXD 1 ← N1 cross correctly. RI#, DSR#, DCD# and CTS# are high, so use UART without hardware flow control. See [FTDI DS_FT231X §3.1, §3.3, Fig. 6.2 p. 19 and MTP defaults](https://ftdichip.com/wp-content/uploads/2021/10/DS_FT231X.pdf).

**Program CBUS2 (pin 7) to VBUS_Sense** and the self-powered descriptor with zero USB power draw. Factory TXLED# is an output. Read back the configuration before qualification. At 5 V the divider produces 3.40 V and draws 0.34 mA. Test both plug orientations, board-only and host-only states, host sleep, power removal, re-enumeration, backfeed and sustained UART traffic. Confirm the two data lines at the connector and device with a scope.

## FPGA, boot and clock

- **U503 XC7A35T FTG256.** Core and BRAM use 1.0 V, VCCAUX and VCCADC G8 use 1.8 V and VCCO banks 0, 14, 15, 34 and 35 use 3.3 V. F8 VCCBATT is grounded. Check startup and minimum rail voltages at the package against [AMD DS181 Tables 2, 5 and 6](https://docs.amd.com/v/u/en-US/ds181_Artix_7_Data_Sheet). The [AMD ball list](https://download.amd.com/adaptive-socs-and-fpgas/developer/adaptive-socs-and-fpgas/package-pinout-files/a7packages/xc7a35tftg256pkg.txt) identifies D13 as MRCC and C11 as SRCC for CLOCK_32M768 and ADC_DCLK.
- **Decoupling count.** [UG483 Table 2-2, FTG256 XC7A35T and note 3](https://docs.amd.com/v/u/en-US/ug483_7Series_PCB) calls for core 100 µF, 2 × 4.7 µF and 3 × 470 nF (C515–520), BRAM 47 µF and 470 nF (C528–529), auxiliary 47 µF, 2 × 4.7 µF and 3 × 470 nF (C542–547). Four nonzero banks have 8 × 4.7 µF and 16 × 470 nF (C509–514, C522–527, C530–541). C550 and C551 provide two 47 µF parts for bank 0 and the four shared banks. Verify effective capacitance, ESR/ESL and mounting paths against Table 2-5.
- **XADC.** G7 is GND. R521–524 ground VREFN H7, VREFP J8, VN J7 and VP H8. Grounding the reference pair selects the [UG480 internal reference, Fig. 6-1](https://docs.amd.com/r/en-US/ug480_7Series_XADC/Reference-Inputs-VREFP-and-VREFN). DXP K8 and DXN K7 are shorted together and returned through R525. This separate external temperature diode connection is unavailable for sensing. Verify its termination with the selected package review checklist before layout.
- **Master SPI.** R520/R519/R504 strap M2/M1/M0 to 001. CFGBVS E7 is high through R508 and PUDC_B L15 high through R514. PROGRAM_B, INIT_B and DONE have 4.7 kΩ pull-ups and TP503/502/501 respectively. Verify DONE rise time and drive configuration during boot. See [AMD UG470 configuration pin tables](https://docs.amd.com/v/u/en-US/ug470_7Series_Config).
- **U502.** [Winbond W25Q64JV Rev. J §§3.1–3.3 and ordering table](https://www.mouser.com/datasheet/2/949/w25q64jv_revj_03272018_plus-1489671.pdf) maps SOIC-208 pins 1/6 to CS# L12 and CLK E8 through the clock link R506. Pins 5/2/3/7 map to IO0–3 J13/J14/K15/K16. Pins 8/4 take +3.3V/GND. R507/512/513 keep CS#, WP# and HOLD# high. Confirm JEDEC ID, quad-enable state, image width and cold boot with JTAG detached.
- **Y501.** [Citizen CSX-750F pin table and FB specifications](https://media.digikey.com/pdf/Data%20Sheets/Citizen%20PDFs/CSX-750FC,FB,FJ.pdf) support OE 1 high, GND 2, output 3 and supply 4 at 3.3 V. The C grade is ±100 ppm. Check 32.768 MHz ±3.277 kHz and duty at both FPGA and ADC. Check the divided 1.024 MHz signal at R3 only after configuration.
- **J501.** VREF pin 2 uses 3.3 V. TMS/TCK/TDO/TDI pins 4/6/8/10 reach M7/L7/N8/N7 respectively. Verify header key orientation, pin 13 ground convention and cable compatibility before first use.

## Sensor and field harness

J601–608 each carry the matching FG0–7 output on pin 1 and individual sense return on pin 2. Continuity-test each pair separately to avoid bypassing the shunt. J609 and J613 use pin 1 and shell for CHASSIS, pins 2/3 for positive/negative. Harness plugs J610/J614 and board headers J611/J615 use pin 1 positive and pin 2 negative. Their mating connection is physical. Check pin correspondence from the mating face through each harness. J616 has the same polarity for the optional reference coil. Keep its first-build population consistent with decision 35.
