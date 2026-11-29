"""Number 12: Vallada Agordina nights 2025 / residents 2025."""
import sys, os, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
z = zipfile.ZipFile(RAW / 'istat_tourism' / 'DCSC_Occupancy_in_collective_accommodation.zip')
data = z.read('2_dati_comunali.xlsx')
rows = xlsx_rows(data, 'Comunali annuali | Annual data')
for i, r in enumerate(rows[:12]):
    print(i + 1, r)
hits = [(i + 1, r) for i, r in enumerate(rows) if any(str(x) in ('025062', '25062') for x in r if x is not None)]
for h in hits:
    print(h)
