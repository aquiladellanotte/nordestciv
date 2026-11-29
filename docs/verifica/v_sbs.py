"""Number 8 (Alleghe value added per person employed) and, for the region, the gap between
value added / persons employed (as the lens computes it) and the source's own per-person column."""
import sys, os, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
print(manifest("istat_sbs", "Tavole.zip"))
z = zipfile.ZipFile(RAW / "istat_sbs" / "Tavole.zip")
data = z.read("Tavole/1. Appendice Statistica Frame territoriale.xlsx")
rows = xlsx_rows(data, "Tav.39_Comuni_Totale")
hdr = next(r for r in rows if r and r[0] == "Ripartizione")
iC, iA, iV, iP = (hdr.index(h) for h in ("Codice Comune Istat", "Addetti", "Valore aggiunto  (migliaia di euro)",
                                          "Valore aggiunto per addetto (migliaia di euro)"))
gaps = []
for n, r in enumerate(rows, 1):
    if len(r) > iP and isinstance(r[iC], str) and r[iC][:3] in REGION_PROV:
        if r[iC] == "025003":
            print("sheet Tav.39_Comuni_Totale, row", n, ":", r[iC], r[6], "addetti", r[iA], "VA k€", r[iV],
                  "VA per addetto (source column) k€", r[iP], "-> VA/addetti =", r[iV] * 1000 / r[iA])
        if isinstance(r[iA], (int, float)) and isinstance(r[iV], (int, float)) and r[iA]:
            own = r[iV] * 1000 / r[iA]
            gaps.append((abs(own - r[iP] * 1000) / (r[iP] * 1000), r[iC], r[6], r[iA], round(own), r[iP]))
gaps.sort(reverse=True)
print(len(gaps), "municipalities; median rel. gap", gaps[len(gaps)//2][0], "; largest:")
for g in gaps[:5]:
    print("  ", g)
