"""Numbers 1, 2 (city population 2025), 6, 7 (province population 2025)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import posas, sll_members, manifest, REGION_PROV

print(manifest("istat_population", "POSAS_2025_it_Comuni.zip"))
print(manifest("istat_population", "POSAS_2025_it_Province.zip"))
print(manifest("situas", "sll_comuni_20260101.json"))
com, _ = posas(2025)
prov, _ = posas(2025, "Province")

for sll in ("0525", "0403"):
    mem = sll_members(sll)
    inside = [m for m in mem if m["PRO_COM_T"][:3] in REGION_PROV]
    outside = [m for m in mem if m["PRO_COM_T"][:3] not in REGION_PROV]
    missing = [m["PRO_COM_T"] for m in inside if m["PRO_COM_T"] not in com]
    tot = sum(com[m["PRO_COM_T"]] for m in inside if m["PRO_COM_T"] in com)
    centre = [m["COMUNE"] for m in mem if m["CC_SLL"] == 1]
    print(sll, mem[0]["DEN_SLL"], "centre", centre, "members", len(mem), "inside", len(inside),
          "outside", [m["PRO_COM_T"] for m in outside], "missing in POSAS 2025", missing, "sum", tot)

# Province totals: published file vs sum of municipalities with that prefix
for code in ("025", "024"):
    s = sum(v for k, v in com.items() if k.startswith(code))
    n = sum(1 for k in com if k.startswith(code))
    print(code, "published", prov.get(code), "sum comuni", s, "n comuni", n)
