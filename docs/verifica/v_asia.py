"""Numbers 3 (Feltre production), 5 (Vicenza science), 13, 14 (district persons employed and LQ)."""
import csv, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import RAW, sll_members, manifest, REGION_PROV

print(manifest("istat_asia", "asia_ul_addetti_ateco3_2024.csv"))
want = {}
for sll in ("0514", "0510", "0401", "0420"):
    mem = sll_members(sll)
    want[sll] = [m["PRO_COM_T"] for m in mem if m["PRO_COM_T"][:3] in REGION_PROV]
    print(sll, mem[0]["DEN_SLL"], len(mem), "members,", len(want[sll]), "in regions; outside:",
          [m["PRO_COM_T"] for m in mem if m["PRO_COM_T"][:3] not in REGION_PROV])
codes_needed = set(c for v in want.values() for c in v) | {"IT"}

val = {}   # (area, code) -> float
with open(RAW / "istat_asia" / "asia_ul_addetti_ateco3_2024.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        a = row["REF_AREA"]
        if a in codes_needed:
            val[(a, row["ECON_ACTIVITY_NACE_2007"])] = float(row["OBS_VALUE"])


def city(sll, codes):
    return sum(val.get((m, c), 0.0) for m in want[sll] for c in codes)


SECTIONS = list("BCDEFGHIJKLMNPQRS")
for sll in want:
    missing = [m for m in want[sll] if (m, "0010") not in val]
    print(sll, "members without ASIA total:", missing,
          "total 0010 =", round(city(sll, ["0010"]), 2), "sum of sections =", round(city(sll, SECTIONS), 2))

print("#3 Feltre production B+C+F:", round(city("0514", ["B", "C", "F"]), 2),
      "parts", [round(city("0514", [s]), 2) for s in "BCF"])
print("#5 Vicenza science M+J:", round(city("0510", ["M", "J"]), 2),
      "parts", [round(city("0510", [s]), 2) for s in "MJ"])

it_tot = val[("IT", "0010")]
print("Italy total 0010:", it_tot, "Italy sum sections:", sum(val[("IT", s)] for s in SECTIONS))
for sll, name, codes in (("0401", "tourist_district 55+56", ["55", "56"]),
                         ("0420", "commercial_hub K", ["K"])):
    emp = city(sll, codes)
    tot = city(sll, ["0010"])
    it = sum(val[("IT", c)] for c in codes)
    lq = (emp / tot) / (it / it_tot)
    print(f"#{sll} {name}: emp {emp:.2f}, city total {tot:.2f}, Italy {it:.2f} / {it_tot:.2f}, LQ {lq:.4f}, share {emp/tot:.4f}")
    if sll == "0420":
        print("   K divisions 64,65,66:", [round(city(sll, [d]), 2) for d in ("64", "65", "66")])
