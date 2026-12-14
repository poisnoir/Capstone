#!/usr/bin/env python3
"""Generate the BRD-01 board BOM from the KiCad schematic.

Columns follow hardware/bom/BOM_template.xls (course format): item, design
reference, description, value, qty, unit, manufacturer, manufacturer P/N,
package, type, supplier, supplier P/N, unit price, extended price, plus
footprint and comments.

Sources, in priority order:
  1. the schematic (kicad-cli flat BOM): references, value, footprint, MPN;
  2. BOM_SYSTEM-01.xlsx sheet "BOM": manufacturer, supplier P/N and CAD price
     for parts it lists (matched on manufacturer part number);
  3. a manufacturer table keyed on part-number prefix (below).
Generic passives keep "Generic" as manufacturer and no part number: nothing is
invented. Prices not in the system BOM are left "TBQ" (to be quoted).

Decision #35: the Ch3 reference front end is DNP on the first build. Those parts
are listed on separate "DNS" lines (CH3_DNP below, derived from netlist
connectivity to REF_COIL / U408 / U407B / AIN3).

Redundancy: spare quantities follow the newsboy model of the course lecture
"Materials procurement" (COEN/ELEC 390, REF-10): QTY stays the per-board count
(template definition); "Spare QTY", "Order QTY" and "Order ext.price" are added
after the template columns, and sheet Spares_newsboy records every assumption.

Usage (from the repo root):
    python3 hardware/bom/gen_bom_brd01.py
Writes hardware/bom/BOM_BRD-01.csv, and BOM_BRD-01.xlsx when openpyxl exists.
"""
import csv
import math
import datetime
import io
import re
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sourcing_brd01 as SRC  # noqa: E402
SCH = ROOT / "hardware/brd-01/kicad/brd-01.kicad_sch"
OUT = ROOT / "hardware/bom"
SYSBOM = OUT / "BOM_SYSTEM-01.xlsx"

CH3_DNP = {"C445", "C449", "C443", "C444", "C447", "C448", "C435", "C439",
           "C437", "D410", "D411", "D412", "D413", "R427", "R429", "R430",
           "R431", "R432", "R433", "R442", "R434", "R441", "R435", "R436",
           "U408"}

# manufacturer by part-number prefix (brand identification only)
with (OUT / "BRD-01_revision_stock.csv").open() as inventory:
    REVISION = {r["MPN"]:r for r in csv.DictReader(inventory)}


MAKERS = [
    ("TMR 6-", "TRACO Power"), ("TLV809", "Texas Instruments"), ("TS5A3159", "Texas Instruments"),
    ("ADR4540", "Analog Devices"), ("SF-1206SA", "Bourns"), ("RT0603", "YAGEO"),
    ("RT1206", "YAGEO"), ("C1210C", "KEMET"),
    ("GRM", "Murata"), ("ERJ-P", "Panasonic"),
    ("C1608X7R", "TDK"), ("C2012X7R", "TDK"), ("C3225X5R", "TDK"),
    ("TNPW", "Vishay Dale"), ("EEU", "Panasonic"), ("CAA572", "TDK"),
    ("BAS70", "Nexperia"), ("BZX384", "Nexperia"), ("SMBJ18A", "STMicroelectronics"),
    ("TPD2EUSB30", "Texas Instruments"), ("SN74LVC", "Texas Instruments"),
    ("DMP6023", "Diodes Inc."), ("0031.8201", "Schurter"), ("0001.2509", "Schurter"),
    ("PJ-079BH", "CUI Devices (Same Sky)"), ("39-30-1020", "Molex"), ("87831", "Molex"),
    ("IO-TXLR3", "IO Audio Technologies"), ("B2B-PH", "JST"), ("BM02B-GHS", "JST"), ("JST PHR", "JST"),
    ("USB4110", "GCT"), ("7448225007", "Würth Elektronik"), ("7447714047", "Würth Elektronik"),
    ("XFL4020", "Coilcraft"), ("XC7A", "AMD"), ("AD7768", "Analog Devices"),
]


def kicad_flat():
    import tempfile
    tmp = Path(tempfile.mkstemp(suffix=".csv")[1])
    cmd = ["kicad-cli", "sch", "export", "bom",
           "--fields", "Reference,Value,Footprint,MPN,Description,${EXCLUDE_FROM_BOARD}",
           "--labels", "Ref,Value,Footprint,MPN,Description,OffBoard",
           "-o", str(tmp), str(SCH)]
    subprocess.run(cmd, capture_output=True, text=True, check=True)
    rows = list(csv.DictReader(io.StringIO(tmp.read_text())))
    tmp.unlink()
    return rows


def system_bom():
    try:
        import openpyxl
    except ImportError:
        return {}
    ws = openpyxl.load_workbook(SYSBOM, data_only=True)["BOM"]
    table = {}
    for r in ws.iter_rows(min_row=9, values_only=True):
        if r[8] and r[1] and not str(r[2] or "").startswith(("REMOVED", "4.096 V reference - NOT")):
            table[str(r[8]).strip()] = {"maker": r[7], "supplier": r[11], "spn": r[12], "price": r[13]}
    return table


def ref_key(r):
    m = re.match(r"([A-Z]+)(\d+)", r)
    return (m.group(1), int(m.group(2))) if m else (r, 0)


def compress(refs):
    """R1,R2,R3,R5 -> R1-R3,R5 (course format: ranges, alphabetical)."""
    refs = sorted(refs, key=ref_key)
    out, run = [], [refs[0]]
    for r in refs[1:]:
        p, n = ref_key(r)
        lp, ln = ref_key(run[-1])
        if p == lp and n == ln + 1:
            run.append(r)
        else:
            out.append(run)
            run = [r]
    out.append(run)
    return ",".join(",".join(x) if len(x) < 3 else f"{x[0]}-{x[-1]}" for x in out)


def package(fp):
    name = fp.split(":")[-1]
    if "TRACO_TMR_6-2423WI" in name:
        return "SIP-8"
    if name == "Fuse_1206_3216Metric":
        return "1206"
    m = re.match(r"[RC]_(\d{4})_", name)
    if m:
        return m.group(1)
    for pat, pk in ((r"CP_Radial_D([\d.]+)mm", r"radial Ø\1 mm"), ("SOT-23-6", "SOT-23-6"),
                    ("SOT-23-5", "SOT-23-5"), ("SOT-223", "SOT-223"), ("SOD-123F", "SOD-123F"),
                    ("SOD-323", "SOD-323"), (r"(SOIC-\d+)", r"\1"), (r"(SSOP-\d+)", r"\1"),
                    (r"(MSOP-\d+)", r"\1"), (r"(LQFP-\d+)", r"\1"), (r"(LFCSP-\d+)", r"\1"),
                    (r"(VQFN-\d+)", r"\1"), (r"(QFN-\d+)", r"\1"), (r"(DFN-\d+)", r"\1"),
                    ("FTG256", "FTBGA-256"), ("WQFN-16", "WQFN-16"), ("B3QFN-20", "B3QFN-20"),
                    ("DO-214AA", "SMB (DO-214AA)"), ("Texas_DRT-3", "X2SON-3"),
                    (r"TestPoint_Pad_D([\d.]+)mm", r"pad Ø\1 mm"), ("R_2512", "2512")):
        m = re.search(pat, name)
        if m:
            return m.expand(pk)
    return name[:24]


def mount(fp):
    name = fp.split(":")[-1]
    if name.startswith("TestPoint"):
        return "PCB pad"
    if any(k in name for k in ("Radial", "THT", "TRACO_TMR_", "Vertical", "Horizontal", "Fuseholder",
                               "BarrelJack", "Mini-Fit", "MGJ2", "B2B-PH")):
        return "thru-hole"
    return "SMD" if name else "off-board"


def maker_for(value, mpn):
    key = mpn or value
    for pre, mk in MAKERS:
        if key.startswith(pre):
            return mk
    return ""


def describe(ref, value, desc):
    revised = {"F202": "Time-delay fuse, 1.6 A", "U401": "4.096 V precision reference",
               "U409": "4.63 V active-low push-pull supervisor", "U410": "SPDT analog reference switch"}
    if ref in revised:
        return revised[ref]
    p = re.match(r"[A-Z]+", ref).group(0)
    if p == "R":
        parts = value.split()
        tol = next((x for x in parts if x.endswith("%")), "")
        pwr = next((x for x in parts if x.endswith("W")), "")
        return "Chip resistor, " + ", ".join(x for x in (parts[0] + " Ω", tol, pwr) if x)
    if p == "C" and not re.match(r"[A-Z]{3}", value):
        v = value.replace(" /", ",")
        diel = " C0G" if ref in ['C421', 'C429', 'C434', 'C442', 'C445', 'C446', 'C449', 'C450'] else ""
        return f"Ceramic capacitor, {v}{diel}"
    if p == "TP":
        return "Test point (copper pad, no part)"
    return desc


def source(l):
    """Apply the cheapest-source table (sourcing_brd01.py); keep the system-BOM price as baseline."""
    l["baseline"] = l["price"] if isinstance(l["price"], (int, float)) else ""
    l["moq"], l["src"] = 1, ""
    if l["mpn"] in REVISION:
        record = REVISION[l["mpn"]]
        l.update(supplier=record["Supplier"], spn=l["mpn"], price="TBQ",
                 moq=50 if l["mpn"]=="RT0603BRE071K58L" else 1,
                 src=(record["Product page"]+" "+record["Notes"]).strip())
        return
    if l["first"].startswith("TP"):
        return
    if l["first"] == "PCB1":
        sup, spn, price, cur, moq, note, url = SRC.PCB
        l.update(supplier=sup, spn=spn, price=round(price / moq, 2), moq=moq, src=note)
        return
    if l["first"] in {"R328", "C204", "R201"}:
        criteria = {"R328": "Confirm 0.25 W rating and startup pulse derating.",
                    "C204": "Verify capacitance under 6 V bias and filter damping with the selected input MLCC.",
                    "R201": "Verify pulse rating during input charging."}
        l.update(supplier="", spn="", price="TBQ", src=criteria[l["first"]])
        return
    hit = SRC.PARTS.get(l["mpn"])
    # Generic capacitor tiers can name a different capacitance and package.
    if not hit and l["first"].startswith("C") and l["maker"] == "TDK" and l["mpn"]:
        if l["price"] == "TBQ":
            l["supplier"] = ""
            l["src"] = "Quote the specified TDK MPN after checking capacitance under bias."
        return
    hit = hit or SRC.PARTS.get(l["value"]) or SRC.PARTS.get(l["value"].split()[0])
    if not hit and l["mpn"].startswith("TNPW"):
        hit = SRC.CATEGORY["R_0p1pct"]
        l["comments"] = "; ".join(x for x in (l["comments"], "Equivalent 0.1 % 25 ppm thin film; TNPW is the design reference") if x)
    if not hit:
        cat = SRC.category(l)
        hit = SRC.CATEGORY.get(cat) if cat else None
    if not hit:
        return
    sup, spn, price, cur, moq, note, url = hit
    cad = price * SRC.FX[cur]
    l.update(supplier=sup, spn=spn, price=round(cad, 4 if cad < 0.1 else 2), moq=moq,
             src=" ".join(x for x in (note, url) if x))


def build():
    flat = kicad_flat()
    sysb = system_bom()
    groups = OrderedDict()
    for r in flat:
        dns = r["Ref"] in CH3_DNP
        off = bool(r["OffBoard"])
        key = (r["Value"], r["Footprint"], r["MPN"], dns, off)
        groups.setdefault(key, []).append(r)
    lines = []
    for (value, fp, mpn, dns, off), rs in groups.items():
        refs = [x["Ref"] for x in rs]
        first = sorted(refs, key=ref_key)[0]
        part = mpn or (value if re.match(r"^[A-Z0-9][A-Z0-9#.,\-/]{5,}$", value.split()[0]) and not re.match(r"^\d+(\.\d+)?[kMunp]?$", value.split()[0]) else "")
        if first.startswith("TP"):
            part = ""
        sb = sysb.get(part) or next((v for k, v in sysb.items() if part and part.startswith(k)), None)
        maker = (sb or {}).get("maker") or maker_for(value, mpn) or ("Generic" if first[0] in "RC" and not part else "")
        price = (sb or {}).get("price")
        comments = []
        if dns:
            comments.append("DNS: Ch3 reference front end, first build (decision #35)")
        if off:
            comments.append("Off-board panel/harness part")
        if first.startswith("U408") is False and "U407" in refs:
            comments.append("Dual: half A = Ch2, half B = Ch3; fitted")
        if not part and first[0] in "RC":
            comments.append("Select at order: value and footprint per schematic")
        lines.append({
            "refs": compress(refs), "first": first,
            "desc": describe(first, value, rs[0]["Description"]),
            "value": value, "qty": len(refs), "unit": "pcs",
            "maker": maker, "mpn": part,
            "package": package(fp), "type": "DNS" if dns else mount(fp),
            "supplier": (sb or {}).get("supplier") or ("" if first.startswith("TP") else "DigiKey"),
            "spn": (sb or {}).get("spn") or "",
            "price": price if price not in (None, "") else ("" if first.startswith("TP") else "TBQ"),
            "footprint": fp.split(":")[-1], "comments": "; ".join(comments),
        })
    lines.sort(key=lambda l: (ref_key(l["first"]), l["type"] == "DNS"))
    lines.append({"refs": "PCB1", "first": "PCB1", "desc": "BRD-01 bare PCB, 6 layers (SIG/GND/SIG/PWR/GND/SIG), 1.6 mm FR-4, ENIG",
                  "value": "BRD-01", "qty": 1, "unit": "pcs", "maker": "JLCPCB", "mpn": "BRD-01 Rev 0.1",
                  "package": "250 × 200 mm", "type": "PCB", "supplier": "JLCPCB", "spn": "",
                  "price": "TBQ", "footprint": "", "comments": "Re-quote: 6-layer stack per decision #36"})
    for i, l in enumerate(lines, 1):
        l["item"] = i
        source(l)
        checks = {
            "C203": "C203/C212 require at least 10 uF effective at 6 V. Check the other uses separately.",
            "C304": "Require at least 150 nF effective at DAC REF.",
            "C403": "Select high quality 1 uF for REF1+ per AD7768-4 Table 10.",
            "R203": "Select 120k 0.1% for both 12 V SET pins.",
            "R327": "Select 9.09k 0.1% for the loaded midpoint.",
        }
        if l["first"] in checks and not l["mpn"]:
            l["spn"] = ""
            l["src"] = checks[l["first"]] + " Budget estimate only. " + l["src"]
        l["ext"] = round(l["price"] * l["qty"], 2) if isinstance(l["price"], (int, float)) and l["type"] != "DNS" else ""
        spares(l)
        if isinstance(l["order"], int) and l["order"] and l["moq"] > l["order"]:
            l["order"] = l["moq"]
            l["src"] = (l["src"] + " | buy raised to supplier minimum").strip(" |")
    return lines, len(flat)




# ---- redundancy: newsboy model (course lecture "Materials procurement", REF-10) --
# Break-even (slide 9): 0 = shipping*p - (part - salvage)*(1 - p)
#   -> order one more unit while P(it is needed) > p* = (part - salvage)/(shipping + part - salvage)
# For a line of n parts, the number lost/damaged during assembly is Binomial(n, q);
# spare k+1 is bought while P(losses >= k+1) > p*.
SHIPPING = 8.00     # CAD, the lecture's Digi-Key shipping figure (slides 8-9)
SALVAGE = 0.00      # prototype leftovers are not resold
LOSS = [            # q: probability one part is lost/damaged in hand assembly (team assumption)
    ("no-lead IC (QFN/LFCSP/DFN/SON/BGA)", 0.30,
     lambda l: l["first"][0] in "UY" and re.search(r"QFN|LFCSP|DFN|SON|FTBGA|WQFN", l["package"] + l["footprint"])),
    ("leaded IC / oscillator", 0.10, lambda l: l["first"][0] in "UYQ"),
    ("0402-0805 chip passive", 0.05, lambda l: l["first"][0] in "RC" and l["package"] in ("0402", "0603", "0805")),
    ("SMD diode / inductor", 0.05, lambda l: l["first"][0] in "DL" and l["type"] == "SMD"),
    ("large passive, connector, module, fuse", 0.02, lambda l: True),
]
# unit price assumed ONLY to compute p* where the system BOM has no price (not shown as a price)
ASSUMED = [("R", 0.10), ("C", 0.15), ("D", 0.40), ("L", 1.00), ("J", 2.00), ("F", 1.50), ("Q", 0.80), ("U", 1.00)]


def binom_tail(n, q, k):
    """P(X >= k) for X ~ Binomial(n, q)."""
    return 1 - sum(math.comb(n, i) * q**i * (1 - q)**(n - i) for i in range(k))


def spares(l):
    l["q"] = l["pstar"] = l["basis"] = ""
    if l["type"] in ("DNS", "PCB pad") or l["first"].startswith("TP"):
        l["spare"], l["order"] = 0, (0 if l["type"] == "DNS" else "")
        return
    if l["type"] == "PCB":
        l["spare"], l["order"], l["basis"] = 4, 5, "fab minimum order (5 boards); team quote CAD 88"
        return
    cls, q = next((name, qq) for name, qq, test in LOSS if test(l))
    if isinstance(l["price"], (int, float)):
        c, basis = float(l["price"]), "cheapest-source price"
    else:
        c, basis = next(v for p, v in ASSUMED if l["first"].startswith(p)), "assumed class price"
    pstar = (c - SALVAGE) / (SHIPPING + c - SALVAGE)
    k = 0
    while binom_tail(l["qty"], q, k + 1) > pstar:
        k += 1
    l.update(spare=k, order=l["qty"] + k, q=q, pstar=round(pstar, 3),
             basis=f"{cls}; {basis} {c:.2f}")


# ---- output in the course template layout (hardware/bom/BOM_template.xls) -------
TEMPLATE_HEAD = ["Item #", "Design Refererence #", "Description", "Value", "QTY", "Unit",
                 "Manufacturer", "Manufacturer Part#", "Package", "Type", "Supplier",
                 "Supplier P/N", "Price", "Ext.price"]
EXTRA_HEAD = ["Spare QTY (newsboy)", "Order QTY", "Order ext.price", "Baseline price (system BOM / DigiKey)", "Footprint", "Comments", "Source / note"]
KEYS = ["item", "refs", "desc", "value", "qty", "unit", "maker", "mpn", "package", "type",
        "supplier", "spn", "price", "ext", "spare", "order", "oext", "baseline", "footprint", "comments", "src"]


def write(lines, nparts):
    rev = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                         capture_output=True, text=True).stdout.strip()
    for l in lines:
        l["oext"] = (round(l["price"] * l["order"], 2)
                     if isinstance(l["price"], (int, float)) and isinstance(l["order"], int) else "")
    total = round(sum(l["ext"] for l in lines if isinstance(l["ext"], float)), 2)
    ototal = round(sum(l["oext"] for l in lines if isinstance(l["oext"], float)), 2)
    tbq = sum(1 for l in lines if l["price"] == "TBQ")
    with open(OUT / "BOM_BRD-01.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(TEMPLATE_HEAD + EXTRA_HEAD)
        for l in lines:
            w.writerow([l[k] for k in KEYS])
    try:
        import openpyxl
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from openpyxl.utils import get_column_letter as col
    except ImportError:
        print("openpyxl not installed: wrote CSV only")
        return total, ototal, tbq
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "BOM_BRD-01"
    bold = Font(bold=True)
    thin = Side(style="thin", color="999999")
    # header block: same cells and merges as the template
    meta = [("Company:", "Concordia University, Department of Electrical and Computer Engineering"),
            ("Project:", "EM AccuBot - Team 25 (ELEC/COEN 490)"),
            ("Design ref.:", "BRD-01 - tracker board (power, coil driver, receiver, FPGA, connectors)"),
            ("Prepared by:", "Team 25"),
            ("Rev.#", None),
            ("Approved by:", "")]
    for r, (a, b) in enumerate(meta, 1):
        ws.cell(r, 1, a).font = bold
        if b is not None:
            ws.cell(r, 2, b)
    ws.cell(5, 2, f"0.1 (schematic {rev})")
    ws.cell(5, 3, "Date:").font = bold
    ws.cell(5, 4, datetime.date.today().isoformat())
    for rng in ("B1:G1", "B2:G2", "B3:G3", "B4:C4", "D5:F5", "B6:C6"):
        ws.merge_cells(rng)
    hr = 8
    for j, h in enumerate(TEMPLATE_HEAD + EXTRA_HEAD, 1):
        c = ws.cell(hr, j, h)
        c.font = bold
        c.fill = PatternFill("solid", fgColor="D9D9D9" if j <= 14 else "FCE4D6")
        c.alignment = Alignment(wrap_text=True, vertical="center")
        c.border = Border(top=thin, bottom=thin, left=thin, right=thin)
    for i, l in enumerate(lines, hr + 1):
        for j, k in enumerate(KEYS, 1):
            c = ws.cell(i, j, l[k])
            c.border = Border(top=thin, bottom=thin, left=thin, right=thin)
            c.alignment = Alignment(vertical="top", wrap_text=j in (2, 3, 20, 21))
            if l["type"] == "DNS":
                c.font = Font(color="808080")
        for j in (13, 14, 17, 18):
            ws.cell(i, j).number_format = "0.00"
    last = hr + len(lines)
    ws.cell(last + 1, 13, "Total:").font = bold
    ws.cell(last + 1, 14, f"=SUM(N{hr + 1}:N{last})").font = bold
    ws.cell(last + 1, 16, "Order total:").font = bold
    ws.cell(last + 1, 17, f"=SUM(Q{hr + 1}:Q{last})").font = bold
    for j in (14, 17):
        ws.cell(last + 1, j).number_format = "0.00"
    ws.cell(last + 2, 4, f"Totals cover priced lines only; {tbq} lines are TBQ (to be quoted). "
                         "Price = cheapest source found 2026-11-29 (LCSC/JLCPCB/distributors), in CAD; re-check before purchase. "
                         "DNS lines are not ordered. Spares: see sheet Spares_newsboy.")
    ws.merge_cells(start_row=last + 2, start_column=4, end_row=last + 2, end_column=14)
    # board summary, as in the template
    inst = [l for l in lines if l["type"] in ("SMD", "thru-hole")]
    smd = [l for l in inst if l["type"] == "SMD"]
    tht = [l for l in inst if l["type"] == "thru-hole"]
    r0 = last + 4
    ws.cell(r0, 3, "Board summary").font = bold
    ws.cell(r0 + 1, 3, "Total # of components to install")
    ws.cell(r0 + 1, 5, sum(l["qty"] for l in inst))
    ws.cell(r0 + 1, 7, "Total BOM items to install")
    ws.cell(r0 + 1, 10, len(inst))
    for k, (name, grp) in enumerate((("SMD", smd), ("thru-hole", tht)), 2):
        ws.cell(r0 + k, 4, name)
        ws.cell(r0 + k, 5, sum(l["qty"] for l in grp))
        ws.cell(r0 + k, 9, name)
        ws.cell(r0 + k, 10, len(grp))
    ws.cell(r0 + 4, 4, "DNS (not installed)")
    ws.cell(r0 + 4, 5, sum(l["qty"] for l in lines if l["type"] == "DNS"))
    widths = [7, 26, 37, 17, 6, 6, 16, 22, 12, 9, 12, 26, 9, 10, 10, 8, 10, 12, 26, 40, 60]
    for j, wdt in enumerate(widths, 1):
        ws.column_dimensions[col(j)].width = wdt
    ws.freeze_panes = ws.cell(hr + 1, 3)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.print_title_rows = f"{hr}:{hr}"

    # assumptions sheet
    sp = wb.create_sheet("Spares_newsboy")
    notes = [
        "Redundancy (spare parts) per the course lecture 'Materials procurement' (COEN/ELEC 390, REF-10), newsboy model.",
        "Break-even, slide 9: 0 = shipping*p - (part - salvage)*(1 - p)  =>  p* = (part - salvage) / (shipping + part - salvage).",
        "Buy one more unit while the probability that it is needed exceeds p*.",
        "For a line of n parts, losses in assembly ~ Binomial(n, q); spare k+1 is bought while P(losses >= k+1) > p*.",
        f"Shipping = {SHIPPING:.2f} CAD (lecture's Digi-Key figure). Salvage = {SALVAGE:.2f} (prototype leftovers not resold).",
        "Loss probability q per part (team assumption; the lecture's example uses 30 % for a chip that may burn):",
    ] + [f"    {name}: q = {qq:.2f}" for name, qq, _ in LOSS] + [
        "Unit prices come from BOM_SYSTEM-01.xlsx; where a line has none, a class price is ASSUMED only to compute p*:",
        "    " + ", ".join(f"{p} {v:.2f}" for p, v in ASSUMED) + " CAD (R, C, D, L, J, F, Q, U).",
        "PCB: order 5 (fab minimum), i.e. 4 spare boards. DNS and test-pad lines: no spares.",
        "Edit LOSS / SHIPPING / ASSUMED in hardware/bom/gen_bom_brd01.py and re-run to change the policy.",
        "",
    ]
    for r, t in enumerate(notes, 1):
        sp.cell(r, 1, t)
    h = len(notes) + 1
    for j, t in enumerate(["Item #", "Design Refererence #", "Value", "QTY", "q", "p*",
                           "Spare QTY", "Order QTY", "Basis"], 1):
        sp.cell(h, j, t).font = bold
    for i, l in enumerate(lines, h + 1):
        for j, k in enumerate(["item", "refs", "value", "qty", "q", "pstar", "spare", "order", "basis"], 1):
            sp.cell(i, j, l[k])
    for j, wdt in enumerate([7, 30, 22, 6, 6, 7, 9, 9, 60], 1):
        sp.column_dimensions[col(j)].width = wdt
    # cost summary
    cs = wb.create_sheet("Cost_summary", 1)
    base = round(sum(l["baseline"] * l["qty"] for l in lines
                     if isinstance(l["baseline"], (int, float)) and l["type"] not in ("DNS", "PCB")), 2)
    same = round(sum(l["ext"] for l in lines if isinstance(l["baseline"], (int, float))
                     and isinstance(l["ext"], float) and l["type"] not in ("DNS", "PCB")), 2)
    parts_board = round(sum(l["ext"] for l in lines if isinstance(l["ext"], float) and l["type"] != "PCB"), 2)
    parts_order = round(sum(l["oext"] for l in lines if isinstance(l["oext"], float) and l["type"] != "PCB"), 2)
    pcb = next(l for l in lines if l["type"] == "PCB")
    fg = SRC.FG_BOARDS
    est = [l["refs"] for l in lines if "est." in str(l.get("src", ""))]
    rows = [
        ("BRD-01 cost summary (CAD)", ""),
        (f"Totals exclude {tbq} lines awaiting quotes." if tbq else "", ""),
        ("Components, one board (cheapest sources)", parts_board),
        ("Components, order quantity (spares + supplier minimums)", parts_order),
        ("BRD-01 bare PCB, JLCPCB 6-layer, 5 boards (team quote)", pcb["oext"]),
        ("Order total, BRD-01 components + 5 PCBs", round(parts_order + pcb["oext"], 2)),
        ("", ""),
        ("FG-01 emitter coil PCBs, 10 boards (team quote; separate assembly, not in BRD-01 lines)", fg[2]),
        ("Order total including FG-01 boards", round(parts_order + pcb["oext"] + fg[2], 2)),
        ("", ""),
        ("Comparison: lines that have a system-BOM (DigiKey) price", ""),
        ("    at system-BOM prices", base),
        ("    at cheapest-source prices", same),
        ("    saving", round(base - same, 2)),
        ("", ""),
        ("Not included: shipping/duties per supplier (LCSC, JLCPCB, Mouser/DigiKey, Farnell),", ""),
        ("enclosure, FG-01 connectors/plates, PEN-01, manipulator.", ""),
        ("FX: 1 USD = 1.425 CAD, 1 EUR = 1.604 CAD (team rates, BOM_SYSTEM-01).", ""),
        (f"Lines priced from estimates (marked 'est.'): {len(est)}", ""),
        ("Sourcing table: hardware/bom/sourcing_brd01.py (supplier, P/N, tier, URL per line).", ""),
        ("Notes: AD7768-4 out of stock at LCSC (fallback DigiKey CAD 49.65); LMH6321MR/NOPB obsolete,", ""),
        ("MRX/NOPB used; MGJ2D151515SC bought genuine Murata, not the LCSC YLPTEC clone; TNPW 0.1 %", ""),
        ("resistors replaced by equivalent 0.1 % 25 ppm thin film; coil-coupling caps are 22 uF 1210 X7R (C_bulk line).", ""),
    ]
    for r, (a, b) in enumerate(rows, 1):
        cs.cell(r, 1, a)
        cs.cell(r, 2, b)
        if isinstance(b, float):
            cs.cell(r, 2).number_format = "0.00"
    for r in (1, 6, 9):
        cs.cell(r, 1).font = bold
        cs.cell(r, 2).font = bold
    cs.column_dimensions["A"].width = 92
    cs.column_dimensions["B"].width = 12
    wb.save(OUT / "BOM_BRD-01.xlsx")
    return total, ototal, tbq


if __name__ == "__main__":
    lines, n = build()
    total, ototal, tbq = write(lines, n)
    sp = sum(l["spare"] for l in lines if isinstance(l["spare"], int) and l["type"] != "PCB")
    print(f"{n} parts -> {len(lines)} lines; board total CAD {total} (incl. PCB share); order total CAD {ototal} (incl. 5 PCBs); "
          f"{sp} spare parts; {tbq} lines TBQ")
    sys.exit(0)
