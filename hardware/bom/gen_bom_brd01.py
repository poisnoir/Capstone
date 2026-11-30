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
connectivity to REF_COIL / U107 / U108B / AIN3).

Usage (from the repo root):
    python3 hardware/bom/gen_bom_brd01.py
Writes hardware/bom/BOM_BRD-01.csv, and BOM_BRD-01.xlsx when openpyxl exists.
"""
import csv
import datetime
import io
import re
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCH = ROOT / "hardware/brd-01/kicad/brd-01.kicad_sch"
OUT = ROOT / "hardware/bom"
SYSBOM = OUT / "BOM_SYSTEM-01.xlsx"

CH3_DNP = {"C138", "C139", "C560", "C561", "C562", "C563", "C564", "C565",
           "C566", "D530", "D531", "D532", "D533", "R560", "R561", "R562",
           "R563", "R564", "R568", "R569", "R570", "R571", "R572", "R573",
           "U107"}

# manufacturer by part-number prefix (brand identification only)
MAKERS = [
    ("TNPW", "Vishay Dale"), ("EEU", "Panasonic"), ("CAA572", "TDK"),
    ("BAS70", "Nexperia"), ("BZX384", "Nexperia"), ("SMBJ18A", "STMicroelectronics"),
    ("TPD2EUSB30", "Texas Instruments"), ("SN74LVC", "Texas Instruments"),
    ("DMP6023", "Diodes Inc."), ("0031.8201", "Schurter"), ("0001.2509", "Schurter"),
    ("PJ-079BH", "CUI Devices (Same Sky)"), ("39-30-1020", "Molex"), ("87831", "Molex"),
    ("IO-TXLR3", "Amphenol"), ("B2B-PH", "JST"), ("BM02B-GHS", "JST"), ("JST PHR", "JST"),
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
    if any(k in name for k in ("Radial", "THT", "Vertical", "Horizontal", "Fuseholder",
                               "BarrelJack", "Mini-Fit", "MGJ2", "B2B-PH")):
        return "THT"
    return "SMD" if name else "off-board"


def maker_for(value, mpn):
    key = mpn or value
    for pre, mk in MAKERS:
        if key.startswith(pre):
            return mk
    return ""


def describe(ref, value, desc):
    p = re.match(r"[A-Z]+", ref).group(0)
    if p == "R":
        parts = value.split()
        tol = next((x for x in parts if x.endswith("%")), "")
        pwr = next((x for x in parts if x.endswith("W")), "")
        return "Chip resistor, " + ", ".join(x for x in (parts[0] + " Ω", tol, pwr) if x)
    if p == "C" and not re.match(r"[A-Z]{3}", value):
        v = value.replace(" /", ",")
        diel = " C0G" if ref in {f"C{i}" for i in range(132, 140)} else ""
        return f"Ceramic capacitor, {v}{diel}"
    if p == "TP":
        return "Test point (copper pad, no part)"
    return desc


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
        if first.startswith("U107") is False and "U108" in refs:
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
        l["ext"] = round(l["price"] * l["qty"], 2) if isinstance(l["price"], (int, float)) and l["type"] != "DNS" else ""
    return lines, len(flat)


HEAD = ["Item #", "Design Reference #", "Description", "Value", "QTY", "Unit", "Manufacturer",
        "Manufacturer Part#", "Package", "Type", "Supplier", "Supplier P/N",
        "Unit price (CAD)", "Ext. price (CAD)", "Footprint", "Comments"]
KEYS = ["item", "refs", "desc", "value", "qty", "unit", "maker", "mpn", "package", "type",
        "supplier", "spn", "price", "ext", "footprint", "comments"]


def write(lines, nparts):
    rev = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                         capture_output=True, text=True).stdout.strip()
    total = round(sum(l["ext"] for l in lines if isinstance(l["ext"], float)), 2)
    tbq = sum(1 for l in lines if l["price"] == "TBQ")
    with open(OUT / "BOM_BRD-01.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEAD)
        for l in lines:
            w.writerow([l[k] for k in KEYS])
    try:
        import openpyxl
        from openpyxl.styles import Font, Alignment, PatternFill
    except ImportError:
        print("openpyxl not installed: wrote CSV only")
        return total, tbq
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "BOM_BRD-01"
    meta = [("Company:", "Concordia University"), ("Project:", "EM AccuBot - Team 25"),
            ("Design ref.:", "BRD-01 - tracker board (power, driver, receiver, FPGA, connectors)"),
            ("Prepared by:", "Team 25 (generated by hardware/bom/gen_bom_brd01.py)"),
            ("Rev.#", f"0.1 / schematic {rev}"), ("Date:", datetime.date.today().isoformat()),
            ("Approved by:", "(sign before order)")]
    for i, (a, b) in enumerate(meta, 1):
        ws.cell(i, 1, a).font = Font(bold=True)
        ws.cell(i, 2, b)
    hr = len(meta) + 2
    for j, h in enumerate(HEAD, 1):
        c = ws.cell(hr, j, h)
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDDDDD")
    for i, l in enumerate(lines, hr + 1):
        for j, k in enumerate(KEYS, 1):
            ws.cell(i, j, l[k])
        if l["type"] == "DNS":
            for j in range(1, len(KEYS) + 1):
                ws.cell(i, j).font = Font(color="888888")
    last = hr + len(lines)
    ws.cell(last + 2, 13, "Total (priced lines):").font = Font(bold=True)
    ws.cell(last + 2, 14, f"=SUM(N{hr+1}:N{last})").font = Font(bold=True)
    ws.cell(last + 3, 13, "Lines to quote (TBQ):")
    ws.cell(last + 3, 14, tbq)
    ws.cell(last + 4, 1, f"{nparts} schematic parts in {len(lines) - 1} lines + PCB. Prices in CAD from "
                         "BOM_SYSTEM-01.xlsx (estimates; re-quote before purchase). DNS lines are not ordered.")
    widths = [6, 30, 46, 22, 6, 6, 20, 24, 14, 9, 10, 26, 10, 10, 30, 48]
    for j, wdt in enumerate(widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(j)].width = wdt
    for row in ws.iter_rows(min_row=hr + 1, max_row=last):
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=c.column in (2, 3, 16))
    ws.freeze_panes = ws.cell(hr + 1, 3)
    ws.page_setup.orientation = "landscape"
    wb.save(OUT / "BOM_BRD-01.xlsx")
    return total, tbq


if __name__ == "__main__":
    lines, n = build()
    total, tbq = write(lines, n)
    print(f"{n} parts -> {len(lines)} lines; priced total CAD {total}; {tbq} lines TBQ")
    sys.exit(0)
