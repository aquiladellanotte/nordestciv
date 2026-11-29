"""MUR, Ufficio Statistica e Studi: students enrolled at each university with its seat in the two regions, from the
"Esplora i dati" pages of ustat.mur.gov.it.

The open-data portal (dati-ustat.mur.gov.it) does not answer from the pipeline's network (docs/FONTI.md, F15); the
public pages carry the same figures. Discovery: the regional index page of each region ("Didattica / <regione> /
Atenei") lists, in its "Istituti" table, the universities of that region with a link to their page; every
university listed there is taken (none is hard-coded). Each university page holds its figures as the data matrix of
a DataTables table in an inline script: table T01-STUD, row "Iscritti", columns Totali, di cui donne, di cui studenti
internazionali, Anno di riferimento. The page says how a figure is counted: a student enrolled ("iscritto") in the
academic year t/t+1 is one enrolled on 31 July of t+1; the figures by university count the students of the
university, the regional totals count the students by the seat of their course (so the two do not add up).

The pages have no versions: the vintage is the academic year they report and the date of retrieval. Under
--offline the cached index pages decide which university pages are read.
"""

from __future__ import annotations

import html
import json
import re

from ..core import fetch
from ..core.source import Source, SourceInfo
from .wikidata_comuni import italian_date

BASE = "https://ustat.mur.gov.it"
# Regional index pages (linked from https://ustat.mur.gov.it/dati/didattica/italia/atenei): region name as the
# site writes it in the "Regione" column, and the page's path.
REGIONS = {
    "Veneto": "/dati/didattica/veneto/atenei",
    "Trentino-Alto Adige": "/dati/didattica/trentino-alto-adige/atenei",
}
_ROW = re.compile(r'<tr>\s*<td>\s*<a href="(/dati/didattica/italia/atenei-[a-z-]+/[A-Za-z0-9-]+)">(.*?)</a>\s*</td>\s*'
                  r"<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>", re.S)
_TABLE = re.compile(r"\$\('#(?P<id>[A-Z0-9-]+)'\)\.DataTable\(\{\s*data:\s*(?P<data>\[.*?\])\s*,\s*columns:\s*"
                    r"(?P<cols>\[.*?\])\s*,\s*paging", re.S)
_TITLE = re.compile(r'title:"([^"]*)"')
_H1 = re.compile(r'<h1 style="text-transform: uppercase;">(.*?)</h1>', re.S)
_TAG = re.compile(r"<[^>]+>")


def _text(s: str) -> str:
    return " ".join(html.unescape(_TAG.sub(" ", s)).split())


def index_rows(page: str) -> list[dict]:
    """[{path, name, region, kind}] from the "Istituti" table of a regional index page, in page order."""
    i = page.find('id="istituti"')
    if i < 0:
        raise ValueError("no 'istituti' table in the index page")
    part = page[i:page.find("</table>", i)]
    rows = [{"path": m.group(1), "name": _text(m.group(2)), "region": _text(m.group(3)), "kind": _text(m.group(4))}
            for m in _ROW.finditer(part)]
    if not rows:
        raise ValueError("the 'istituti' table has no rows")
    return rows


def data_tables(page: str) -> dict[str, dict]:
    """{table id: {columns: [titles], rows: [[cells]]}} for every DataTables matrix in the page's scripts. Cells are
    the strings of the page; column titles and cells lose their tooltip markup."""
    out = {}
    for m in _TABLE.finditer(page):
        data = m.group("data")
        data = re.sub(r",\s*\]", "]", data)  # a trailing comma (T03-DSU) is not JSON
        rows = json.loads(data)
        out[m.group("id")] = {"columns": [_text(t) for t in _TITLE.findall(m.group("cols"))],
                              "rows": [[_text(c) if isinstance(c, str) else c for c in r] for r in rows]}
    return out


def _count(v) -> int | None:
    """'72543' -> 72543; '-' or '' -> None."""
    v = str(v).replace(".", "").strip()
    return int(v) if v.isdigit() else None


def enrolment(page: str) -> dict:
    """{name, enrolled, women, international, year} from a university page (table T01-STUD, row "Iscritti").
    ValueError if the table or the row is missing or its columns are not the expected ones."""
    tables = data_tables(page)
    t = tables.get("T01-STUD")
    if t is None:
        raise ValueError("no T01-STUD table")
    cols = t["columns"]
    if len(cols) < 5 or cols[1] != "Totali" or not cols[4].startswith("Anno"):
        raise ValueError(f"unexpected T01-STUD columns {cols}")
    row = next((r for r in t["rows"] if str(r[0]).startswith("Iscritti")), None)
    if row is None:
        raise ValueError("no 'Iscritti' row in T01-STUD")
    h1 = _H1.search(page)
    return {"name": _text(h1.group(1)) if h1 else None, "enrolled": _count(row[1]), "women": _count(row[2]),
            "international": _count(row[3]), "year": str(row[4]).strip() or None}


def _rel(path: str) -> str:
    return path.strip("/").replace("dati/didattica/", "").replace("/", "_") + ".html"


class MurUstat(Source):
    info = SourceInfo(
        id="mur_ustat",
        title="MUR, Ufficio Statistica e Studi: iscritti per ateneo",
        publisher="Ministero dell'Università e della Ricerca, Ufficio Statistica e Studi",
        homepage="https://ustat.mur.gov.it/dati/didattica/italia/atenei",
        license="IODL 2.0. Fonte: MIUR, Ufficio Statistica e Studi",
        description="Per ogni ateneo con sede in Veneto o in Trentino-Alto Adige (elencati nelle pagine regionali "
        "«Didattica / Atenei» del portale USTAT): gli iscritti dell'anno accademico più recente (studenti iscritti al "
        "31 luglio dell'anno accademico), con donne e studenti internazionali. I dati sono per ateneo, non per sede: "
        "le sedi distaccate non sono distinte. Il portale dei dati aperti non risponde da questa rete: i numeri sono "
        "letti dalle pagine «Esplora i dati», dove stanno come tabella.",
        used_for=["Meraviglie: università in ordine di iscritti"],
    )

    def fetch(self, force=False):
        for region, path in REGIONS.items():
            page = self.download(BASE + path, _rel(path), force=force)
            rows = index_rows(page.read_text(encoding="utf-8"))
            for r in rows:
                if r["region"] != region:
                    continue
                uni = self.download(BASE + r["path"], _rel(r["path"]), force=force)
                try:
                    enrolment(uni.read_text(encoding="utf-8"))
                except ValueError as exc:  # not the page we expect: do not keep it
                    self.discard(_rel(r["path"]))
                    raise ValueError(f"{BASE + r['path']}: {exc}") from exc

    def process(self):
        manifest = fetch.read_manifest(self.id)
        files, universities = [], []
        for region, path in REGIONS.items():
            rel = _rel(path)
            files.append(rel)
            for r in index_rows((self.raw_dir / rel).read_text(encoding="utf-8")):
                if r["region"] != region:
                    continue
                urel = _rel(r["path"])
                files.append(urel)
                e = enrolment((self.raw_dir / urel).read_text(encoding="utf-8"))
                universities.append({"id": r["path"].rsplit("/", 1)[-1], "name": r["name"], "title": e["name"],
                                     "region": region, "kind": r["kind"], "url": BASE + r["path"],
                                     **{k: e[k] for k in ("enrolled", "women", "international", "year")}})
        universities.sort(key=lambda u: (-(u["enrolled"] or 0), u["id"]))
        years = sorted({u["year"] for u in universities if u["year"]})
        dates = sorted(manifest[f]["retrieved"] for f in files if f in manifest)
        print(f"    {len(universities)} universities: "
              + "; ".join(f"{u['name']} {u['enrolled']}" for u in universities) + f" (years {years})")
        return {
            "vintage": f"MUR-USTAT, iscritti a.a. {', '.join(years)}" + (f", consultato il {italian_date(dates[-1])}" if dates else ""),
            "_files": files,
            "years": years,
            "universities": universities,
        }
