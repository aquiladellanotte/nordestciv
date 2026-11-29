"""Number 4: Legnago food = employed residents in agriculture (A), census 2021, members in the regions."""
import csv, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import RAW, sll_members, manifest, REGION_PROV, situas

print(manifest("istat_census_jobs", "occupati_settore_comuni_2021.csv"))
print(manifest("situas", "crosswalk_20181231_20260101.json"))
to2026 = {r["PRO_COM_T_DT_IN"]: r["PRO_COM_T_DT_FI"] for r in situas("crosswalk_20181231_20260101.json") if "PRO_COM_T_DT_IN" in r}  # one row (Misiliscemi, Sicily, created 2021) has no old code
mem = sll_members("0502")
inside = {m["PRO_COM_T"] for m in mem if m["PRO_COM_T"][:3] in REGION_PROV}
print("Legnago SLL:", len(mem), "members,", len(inside), "in regions")

a = {}
with open(RAW / "istat_census_jobs" / "occupati_settore_comuni_2021.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        if row["BRANCH_ECON_ACT"] == "A" and row["GENDER"] == "T" and row["AGE_CLASS"] == "Y_GE15":
            a[row["REF_AREA"]] = a.get(row["REF_AREA"], 0) + int(row["OBS_VALUE"])
tot = 0
used = []
for old, v in a.items():
    new = to2026.get(old, old)
    if new in inside:
        tot += v
        used.append((old, new, v))
print("source codes used:", len(used), "of which remapped:", [u for u in used if u[0] != u[1]])
print("members without an A row:", sorted(inside - {u[1] for u in used}))
print("#4 Legnago food (A, residents 2021):", tot)
