"""What the map covers. Everything that depends on the territory or on the hex size is derived from these constants,
so trying 1 km or 2 km hexes, or adding a region, means editing this file and rebuilding.
"""

HEX_KM = 1.5  # hex radius (centre to corner): 5.85 km2 per hex
MARGIN_KM = 15.0  # fogged land and sea drawn around the two regions

# ISTAT region codes: Trentino-Alto Adige/Suedtirol and Veneto. Boundaries as of 1 January of BOUNDARY_YEAR.
REGIONS = ("04", "05")
BOUNDARY_YEAR = 2026

# Whole degrees enclosing the map rectangle (regions + margin): which raster tiles and OpenStreetMap window to fetch.
# The world builder checks that the projected map really fits inside.
LON = (10, 14)  # west edge, east edge
LAT = (44, 48)  # south edge, north edge
