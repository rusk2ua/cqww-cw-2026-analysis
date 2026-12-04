"""Parse RBN node table (work/ext/skt.html) into skimmer -> grid/lat/lon CSV."""
import re, pathlib, csv
ROOT = pathlib.Path(__file__).resolve().parents[1]
html = (ROOT / "work/ext/skt.html").read_text(errors="replace")
rows = re.findall(r'c=([^&"]+)&t=de".*?</td>\s*<td class="right">\s*([^<]*)</a></td>\s*<td>([A-Za-z0-9]*)</td>', html, re.S)

def grid2ll(g):
    g = g.upper()
    if len(g) < 4: return None, None
    lon = (ord(g[0]) - 65) * 20 - 180 + int(g[2]) * 2
    lat = (ord(g[1]) - 65) * 10 - 90 + int(g[3])
    if len(g) >= 6:
        lon += (ord(g[4]) - 65) * (2 / 24) + 1 / 24
        lat += (ord(g[5]) - 65) * (1 / 24) + 1 / 48
    else:
        lon += 1; lat += 0.5
    return round(lat, 4), round(lon, 4)

with open(ROOT / "work/skimmers.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["skimmer", "bands", "grid", "lat", "lon"])
    for c, b, g in rows:
        try: lat, lon = grid2ll(g)
        except Exception: lat = lon = None
        w.writerow([c.strip(), b.strip(), g, lat, lon])
print(len(rows), "nodes parsed")
