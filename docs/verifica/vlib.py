"""Small independent readers for the raw files (standard library only, no pipeline code)."""
import csv
import hashlib
import io
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
REGION_PROV = {f"0{n}" for n in range(21, 30)}   # 021..029: BZ, TN, VR, VI, BL, TV, VE, PD, RO


def manifest(src, name):
    m = json.loads((RAW / src / "manifest.json").read_text(encoding="utf-8"))[name]
    h = hashlib.sha256((RAW / src / name).read_bytes()).hexdigest()
    return {"url": m["url"], "retrieved": m["retrieved"], "sha_ok": h == m["sha256"], "sha256": h}


# ---------- Istat POSAS population ----------
def posas(year, level="Comuni"):
    """{code: total residents} from the age-999 row ("Totale" column)."""
    z = zipfile.ZipFile(RAW / "istat_population" / f"POSAS_{year}_it_{level}.zip")
    text = z.read(z.namelist()[0]).decode("utf-8-sig")
    lines = text.splitlines()[1:]          # line 1 = title
    out, bands = {}, {}
    for row in csv.DictReader(lines, delimiter=";"):
        code = row[list(row)[0]]
        age = int(row["Età"])
        tot = int(row["Totale"])
        if age == 999:
            out[code] = tot
        else:
            bands.setdefault(code, {})[age] = tot
    return out, bands


# ---------- Situas ----------
def situas(name):
    return json.loads((RAW / "situas" / name).read_text(encoding="utf-8"))["resultset"]


def sll_members(sll):
    return [r for r in situas("sll_comuni_20260101.json") if r["COD_SLL"] == sll]


def crosswalk():
    """old code -> 2026 code, from Situas report 99 (31/12/2018 -> 01/01/2026)."""
    rs = situas("crosswalk_20181231_20260101.json")
    return rs


# ---------- minimal xlsx reader ----------
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "pr": "http://schemas.openxmlformats.org/package/2006/relationships"}


def _col(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def xlsx_sheets(data):
    z = zipfile.ZipFile(io.BytesIO(data) if isinstance(data, bytes) else data)
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = {r.get("Id"): r.get("Target") for r in rels.findall("pr:Relationship", NS)}
    sheets = {}
    for s in wb.find("m:sheets", NS):
        rid = s.get("{%s}id" % NS["r"])
        t = target[rid]
        t = t.lstrip("/")
        if not t.startswith("xl/"):
            t = "xl/" + t
        sheets[s.get("name")] = t
    return z, sheets


def xlsx_rows(data, sheet):
    z, sheets = xlsx_sheets(data)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    root = ET.fromstring(z.read(sheets[sheet]))
    rows = []
    for row in root.iter("{%s}row" % NS["m"]):
        vals = {}
        for c in row.findall("m:c", NS):
            t = c.get("t")
            v = c.find("m:v", NS)
            if t == "s":
                val = shared[int(v.text)]
            elif t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
            elif v is None:
                val = None
            else:
                val = v.text
                try:
                    f = float(val)
                    val = int(f) if f.is_integer() and "." not in val and "E" not in val else f
                except ValueError:
                    pass
            vals[_col(c.get("r"))] = val
        width = max(vals) + 1 if vals else 0
        rows.append([vals.get(i) for i in range(width)])
    return rows
