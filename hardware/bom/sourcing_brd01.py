"""Cheapest-source table for the BRD-01 BOM (researched 2026-11-29).

Each entry gives the cheapest credible single-board source found, at the quantity
tier we would actually buy. Prices are web snapshots (LCSC / JLCPCB parts /
distributors); re-check stock and price on the live page before ordering.
AliExpress was searched for the passive kits and the FPGA: kits cost more than
buying the needed values from LCSC, and no trustworthy AliExpress listing was
found for the precision ICs (counterfeit risk), so none is used.

Fields: supplier, supplier P/N, unit price, currency, minimum buy, note, source URL.
"est." in a note = engineering estimate for a cheap discrete, not a quote.
"""

FX = {"CAD": 1.0, "USD": 1.425, "EUR": 1.604}   # team rates, BOM_SYSTEM-01 README (Oct 2026)

# keyed on manufacturer part number (value field for ICs/connectors)
PARTS = {
    "XC7A35T-1FTG256C": ("LCSC", "C1521698", 31.31, "USD", 1, "1+ price; 510 in stock", "https://lcsc.com/product-detail/Programmable-Logic-Device-CPLDs-FPGAs_AMD-XILINX-XC7A35T-1FTG256C_C1521698.html"),
    "AD7768-4BSTZ-RL7": ("LCSC", "C578516 (AD7768-4BSTZ tray)", 23.08, "USD", 1, "LCSC showed 0 stock: fallback DigiKey CAD 49.65", "https://www.lcsc.com/product-image/C578516.html"),
    "DAC80508MRTET": ("LCSC", "C2679540", 17.35, "USD", 1, "1+; low stock (2)", "https://lcsc.com/product-detail/Digital-to-Analog-Converters-DAC_Texas-Instruments-DAC80508MRTET_C2679540.html"),
    "LMH6321MR/NOPB": ("LCSC", "C1879734 (LMH6321MRX/NOPB)", 5.02, "USD", 1, "MR/NOPB is obsolete per TI; MRX/NOPB is the same die on reel", "https://www.lcsc.com/product-image/C1879734.html"),
    "OPA192IDBVR": ("LCSC", "C139648", 1.05, "USD", 1, "", "https://www.lcsc.com/product-image/C139648.html"),
    "LTC1563-2IGN#PBF": ("LCSC", "C580401", 8.87, "USD", 1, "", "https://lcsc.com/product-detail/image/LTC1563-2IGN-PBF_C580401.html"),
    "OPA2192IDR": ("LCSC", "C110074", 1.12, "USD", 1, "", "https://www.lcsc.com/product-image/C110074.html"),
    "ADR434BRZ": ("JLCPCB parts", "C659558", 11.86, "USD", 1, "", "https://jlcpcb.com/partdetail/AnalogDevices-ADR434BRZ/C659558"),
    "ADA4940-2ACPZ": ("LCSC", "C515889 (-R7 reel)", 7.66, "USD", 1, "", "https://www.lcsc.com/product-image/C515889.html"),
    "INA163UA": ("JLCPCB parts", "C2868965", 5.35, "USD", 1, "LCSC lists 10.39", "https://jlcpcb.com/partdetail/TexasInstruments-INA163UA/C2868965"),
    "TPS7A4701RGWR": ("LCSC", "C90084", 2.46, "USD", 1, "", "https://www.lcsc.com/product-image/C90084.html"),
    "TPSM63604RDLR": ("LCSC", "C5219289", 11.17, "USD", 1, "low stock (3)", "https://lcsc.com/product-detail/DC-DC-Converters_Texas-Instruments-TPSM63604RDLR_C5219289.html"),
    "LT3045EDD-1#TRPBF": ("DigiKey", "LT3045EDD-1#TRPBF", 7.84, "USD", 1, "LCSC C666576 1+ not confirmed", "https://www.digikey.com/en/product-highlight/l/linear-tech/lt3045-20-v-500-ma-ultralow-noise-ldo-regulator"),
    "LT3093EMSE#TRPBF": ("LCSC", "C670482 (LT3093EMSE#PBF tube)", 9.81, "USD", 1, "1+ taken from LT3093IMSE listing (upper bound)", "https://www.lcsc.com/product-image/C670482.html"),
    "MGJ2D151515SC": ("ichome (Murata genuine)", "MGJ2D151515SC", 8.46, "USD", 1, "LCSC sells a YLPTEC clone at 1.65 USD: not used (isolation part)", "https://ichome.com/product-detail/murata-power-solutions/mgj2d151515sc"),
    "TPS62130ARGTR": ("LCSC", "C337502", 0.74, "USD", 1, "", "https://www.lcsc.com/product-image/C337502.html"),
    "TLV3201AIDBVR": ("LCSC", "C105188", 0.38, "USD", 1, "", "https://www.lcsc.com/product-image/C105188.html"),
    "FT231XQ": ("LCSC", "C132159 (FT231XQ-R)", 4.37, "USD", 1, "", "https://www.lcsc.com/product-image/C132159.html"),
    "W25Q64JVSSIQ": ("LCSC", "C179171", 0.97, "USD", 1, "", "https://www.lcsc.com/product-image/C179171.html"),
    "CSX750FBC32.768M-UT": ("DigiKey", "CSX-750FBC32768000T", 2.15, "USD", 1, "EOL warning; confirm suffix", "https://www.findchips.com/detail/csx-750fbc32768000t/Citizen-Finedevice-Co-Ltd"),
    "SN74LVC2G07DBVR": ("LCSC", "C37708", 0.12, "USD", 1, "est. 1+ (reel 0.047)", "https://www.lcsc.com/product-image/C37708.html"),
    "TPD2EUSB30DRTR": ("LCSC", "C97502", 0.48, "USD", 1, "", "https://www.lcsc.com/product-image/C97502.html"),
    "DMP6023LE-13": ("LCSC", "C154901", 0.42, "USD", 1, "", "https://www.lcsc.com/product-detail/MOSFETs_Diodes-Incorporated-DMP6023LE-13_C154901.html"),
    "CAA572X7R1E107M670LJ": ("Mouser", "810-CAA572X7R1E107MJ", 12.82, "USD", 10, "10+ tier cheaper than 9 at 17.32", "https://www.edinventory.com/parts/caa572x7r1e107m670lj_tdk-corporation"),
    "EEUFR1V102": ("LCSC", "C128518", 0.57, "USD", 1, "", "https://lcsc.com/product-detail/Aluminum-Electrolytic-Capacitors-Leaded_PANASONIC-EEUFR1V102_C128518.html"),
    "EEUFR1E102": ("LCSC", "EEUFR1E102", 0.57, "USD", 1, "est. from EEUFR1V102", "https://www.lcsc.com/product-image/C128518.html"),
    "EEU-FR1V680": ("LCSC", "EEU-FR1V680", 0.30, "USD", 1, "est.", ""),
    "XFL4020-222MEC": ("LCSC", "C122469", 0.85, "USD", 1, "", "https://www.lcsc.com/product-image/C122469.html"),
    "XFL4020-102MEC": ("LCSC", "XFL4020-102MEC", 0.85, "USD", 1, "est. from -222MEC", "https://www.lcsc.com/product-image/C122469.html"),
    "7448225007": ("Farnell", "2894620", 5.41, "EUR", 1, "", "https://it.farnell.com/en-IT/wurth-elektronik/7448225007/common-mode-choke-700uh-5a-rad/dp/2894620"),
    "7447714047": ("Novapart", "7447714047", 1.15, "EUR", 1, "est. single-unit", "https://novapart.co/products/7447714047/power-inductor-smd-47-h-7-a-shielded-8-we-pd"),
    "39-30-1020": ("TTI", "39-30-1020", 0.25, "USD", 1, "", "https://api-websites-cached.sourceesb.com/part/0039301020~molex"),
    "PJ-079BH": ("Base On Chip", "PJ-079BH", 1.38, "USD", 1, "", "https://www.baseonchip.com/products/PJ-079BH-03741826"),
    "USB4110-GF-A": ("LCSC", "C5143397", 1.04, "USD", 1, "", "https://www.lcsc.com/product-image/C5143397.html"),
    "87831-1420": ("Mouser", "87831-1420", 1.92, "USD", 1, "single-unit; cheaper only in multiples of 150", "https://www.electronicsdatasheets.com/manufacturers/molex/parts/87831-1420"),
    "0031.8201": ("LCSC", "C3204125 + fuse 0001.2509", 1.85, "USD", 1, "holder 0.85 + 3.15 A cartridge est. 1.00", "https://lcsc.com/product-detail/Fuseholders_SCHURTER-0031-8201_C3204125.html"),
    "B2B-PH-K-S": ("LCSC", "B2B-PH-K-S", 0.05, "USD", 1, "est.", ""),
    "BM02B-GHS-TBT": ("LCSC", "BM02B-GHS-TBT", 0.30, "USD", 1, "est.", ""),
    "IO-TXLR3-M-PS-1": ("DigiKey", "1937-IO-TXLR3-M-PS-1-ND", 8.41, "CAD", 1, "system BOM price", ""),
    "JST PHR-2 harness plug": ("LCSC", "PHR-2 + SPH crimps", 0.10, "USD", 1, "est.", ""),
    "SMBJ18A": ("LCSC", "SMBJ18A", 0.05, "USD", 1, "est.", ""),
    "BAS70H,115": ("LCSC", "BAS70H,115", 0.03, "USD", 1, "est.", ""),
    "BZX38450-C12X": ("LCSC", "BZX384-C12", 0.02, "USD", 1, "est.", ""),
}

# generic passives, by category (LCSC representative parts and their buy tiers)
CATEGORY = {
    "R_1pct": ("LCSC", "e.g. UNI-ROYAL 0603WAF series (C25804 for 10k)", 0.0012, "USD", 100,
               "per-value strip of 100", "https://www.lcsc.com/product-image/C25804.html"),
    "R_0p1pct": ("LCSC", "e.g. Viking ARG03BTC 0.1 % 25 ppm thin film (C309083 for 10k)", 0.0178, "USD", 20,
                 "20+ tier", "https://www.lcsc.com/datasheet/lcsc_datasheet_Viking-Tech-ARG03BTC1002_C309083.pdf"),
    "R_sense": ("DigiKey", "1.00 ohm 0.1 % 0.5 W 2512", 1.50, "CAD", 1, "system BOM price", ""),
    "C_0603": ("LCSC", "e.g. Samsung CL10B104KB8NNNC (C1591) / CL10 C0G series", 0.0066, "USD", 100,
               "100+ tier", "https://www.lcsc.com/product-image/C1591.html"),
    "C_bulk": ("LCSC", "e.g. Samwha CS3225X7R226K250NRL (C2918511)", 0.08, "USD", 10,
               "10+ tier; used for 0805-1210 MLCCs >= 1 uF", "https://www.lcsc.com/product-detail/C2918511.html"),
}

PCB = ("JLCPCB", "6-layer, 250 x 200 mm, qty 5", 88.00, "CAD", 5, "team quote, 5 boards", "")
FG_BOARDS = ("JLCPCB", "FG-01 emitter coil PCB, qty 10", 50.00, "CAD", "team quote, 10 boards")


def category(line):
    v, ref, pkg = line["value"], line["first"], line["package"]
    if ref.startswith("R"):
        if pkg == "2512":
            return "R_sense"
        return "R_0p1pct" if "0.1%" in v else "R_1pct"
    if ref.startswith("C"):
        return "C_0603" if pkg == "0603" else "C_bulk"
    return None
