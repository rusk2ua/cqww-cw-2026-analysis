"""Export small JSON datasets ({rows, meta}) for the web page from work/out tables. Writes web/data/*.json."""
import json
import pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "work/out"
WEB = ROOT / "web/data"
WEB.mkdir(parents=True, exist_ok=True)
CALLS = ["N2IC", "ND7K", "K6LL", "K1DG"]

META = [
    {"label": "Input", "value": "RBN raw daily files 20261128.csv and 20261129.csv (reversebeacon.net), CW spots 0000Z 28 Nov to 2359Z 29 Nov 2026; "
                                "RBN node list for skimmer grids (fetched 4 Dec 2026); GFZ Kp_ap_Ap_SN_F107_nowcast for Kp."},
    {"label": "Analysis", "value": (ROOT / "scripts/03_analysis.py").read_text(), "type": "code", "lang": "python"},
    {"label": "Export", "value": pathlib.Path(__file__).read_text(), "type": "code", "lang": "python"},
]


def write(name, df):
    rows = json.loads(df.to_json(orient="records", date_format="iso"))
    (WEB / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": META}))
    print(name, len(rows))


# matched-model results: vs N2IC on every band, and the 15 m head-to-head vs K1DG
fe = pd.read_csv(OUT / "fixed_effects_snr.csv")
fk = pd.read_csv(OUT / "fixed_effects_15m_vs_k1dg.csv")
cols = ["band", "rx_region", "station", "vs", "db", "se_db", "n_station_spots", "n_ref_spots", "skimmers_used"]
write("signal", pd.concat([fe[cols], fk[cols]], ignore_index=True))

# one row per station
tot = pd.read_csv(OUT / "station_totals.csv", index_col=0)
act = pd.read_csv(OUT / "active_minutes_by_band.csv", index_col=0)
pat = pd.read_csv(OUT / "operating_pattern.csv", index_col=0)
fl = pd.read_csv(OUT / "pct_spots_within_3db_of_floor.csv", index_col=0)
st = pd.DataFrame({
    "call": CALLS,
    "spots": [int(tot.loc[c, "spots"]) for c in CALLS],
    "skimmers": [int(tot.loc[c, "skimmers"]) for c in CALLS],
    "eu_skimmers": [int(tot.loc[c, "eu_skimmers"]) for c in CALLS],
    "hours_spotted": [float(act.loc[c, "total_active_h"]) for c in CALLS],
    "hours_silent": [float(pat.loc[c, "silent_h"]) for c in CALLS],
    "hours_15m": [round(act.loc[c, "15m"] / 60, 1) for c in CALLS],
    "hours_40m": [round(act.loc[c, "40m"] / 60, 1) for c in CALLS],
    "pct_other_band_2min": [float(pat.loc[c, "pct_spots_other_band_within_2min"]) for c in CALLS],
    "median_wpm": [float(tot.loc[c, "median_wpm"]) for c in CALLS],
    "pct_near_floor_15m": [float(fl.loc[c, "15m"]) for c in CALLS],
})
write("stations", st)

# 15 m European reach per hour
sh = pd.read_csv(OUT / "hourly_eu_share.csv")
sh = sh[sh.band == "15m"][["hour", "call", "spots", "eu_skimmers", "eu_skimmers_active", "eu_share_pct"]]
sh["hour"] = pd.to_datetime(sh.hour).dt.strftime("%Y-%m-%dT%H:%MZ")
write("eu15", sh)

# all-band distinct skimmers per hour
ra = pd.read_csv(OUT / "hourly_reach_allbands.csv")
ra["hour"] = pd.to_datetime(ra.hour).dt.strftime("%Y-%m-%dT%H:%MZ")
write("reach", ra)

# contest-wide NA -> EU, per hour and band
cd = pd.read_csv(OUT / "conditions_hourly.csv")
cd = cd[cd.band.isin(["40m", "20m", "15m", "10m"])][["hour", "band", "na_calls_heard_in_eu", "eu_skimmers_active"]].fillna(0)
cd["hour"] = pd.to_datetime(cd.hour).dt.strftime("%Y-%m-%dT%H:%MZ")
write("cond", cd)

kp = pd.read_csv(OUT / "geomagnetic.csv")
kp = kp[kp.start >= "2026-11-28"]
kp["start"] = pd.to_datetime(kp.start).dt.strftime("%Y-%m-%dT%H:%MZ")
write("kp", kp[["start", "kp", "ap", "daily_ap", "f107_obs", "sunspot_number"]])
