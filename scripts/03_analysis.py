"""CQWW CW 2026 RBN comparison: N2IC (NM), ND7K (AZ, M/S), K6LL (AZ, remote at KW7MM, SB15), K1DG (NH, SB15).
Writes tables to work/out/*.csv and parquet. Method follows nyqp-2026-analysis/scripts/03_analysis.py,
adapted for a 48-hour all-band DX contest and for RBN-only spot validation (no logs)."""
import pathlib
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "work/out"
OUT.mkdir(parents=True, exist_ok=True)

START, END = pd.Timestamp("2026-11-28 00:00"), pd.Timestamp("2026-11-30 00:00")
CALLS = ["N2IC", "ND7K", "K6LL", "K1DG"]
BANDS = ["160m", "80m", "40m", "20m", "15m", "10m"]
SB15 = {"K6LL", "K1DG"}
# Station locations. K6LL and ND7K from the grids of the KW7MM and ND7K RBN nodes (reversebeacon.net node list,
# fetched 2026-12-04); K6LL operated remotely at the KW7MM station (per Rus). N2IC and K1DG are approximate
# state-level positions (no RBN node); they only set the distance bins, never the paired/fixed-effects results.
LOC = {"N2IC": (34.4, -106.1), "ND7K": (34.0625, -112.7917), "K6LL": (32.5208, -110.9583), "K1DG": (43.0, -71.6)}
LOC_NOTE = {"N2IC": "approx. (NM)", "ND7K": "DM34OB (RBN node)", "K6LL": "DM42MM (KW7MM RBN node)", "K1DG": "approx. (NH)"}
ZONES = [0, 1000, 3000, 6000, 9000, 20001]
ZLAB = ["<1000 km", "1000–3000 km", "3000–6000 km", "6000–9000 km", ">9000 km"]
REGIONS = ["EU", "NA-E", "NA-W", "JA", "AS", "SA", "OC", "AF"]


def km(lat1, lon1, lat2, lon2):
    la1, lo1, la2, lo2 = map(np.radians, [lat1, lon1, lat2, lon2])
    a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


sk = pd.read_csv(ROOT / "work/skimmers.csv").drop_duplicates("skimmer")
t = pd.read_parquet(ROOT / "work/rbn_targets.parquet")
for c in ["skimmer", "band", "de_cont", "de_pfx", "mode"]:
    t[c] = t[c].astype(str)
t = t.merge(sk[["skimmer", "grid", "lat", "lon"]], on="skimmer", how="left")
t["km"] = [km(*LOC[c], la, lo) if pd.notna(la) else np.nan for c, la, lo in zip(t.call, t.lat, t.lon)]
t["km"] = t.km.round(0)
t["zone"] = pd.cut(t.km, ZONES, labels=ZLAB)


def region(r):
    if r.de_cont == "NA":
        if pd.isna(r.lon):
            return "NA-W" if r.de_pfx in ("K7", "W7", "N7", "K6", "W6", "N6", "VE7", "KH6", "KL") else "NA-E"
        return "NA-W" if r.lon < -100 else "NA-E"
    if r.de_cont == "AS":
        return "JA" if r.de_pfx == "JA" else "AS"
    return r.de_cont


t["region"] = t.apply(region, axis=1)
t = t.sort_values(["call", "date"]).reset_index(drop=True)

# ---------- 0. Spot screening (no logs) ----------
# Keep a spot only if (a) it is on a contest band (no WARC), (b) for single-band 15 m entries it is on 15 m, and
# (c) it is corroborated: another skimmer spotted the same call on the same band within +-1 kHz and +-10 min.
# Isolated single-skimmer spots are where skimmer misreads concentrate.
t["reason"] = ""
t.loc[~t.band.isin(BANDS), "reason"] = "non-contest band"
t.loc[t.call.isin(SB15) & (t.band != "15m") & (t.reason == ""), "reason"] = "off-band for SB15 entry"


def corroborated(g):
    g = g.sort_values("date")
    d, f, s = g.date.values, g.freq.values, g.skimmer.values
    ok = np.zeros(len(g), bool)
    lo = hi = 0
    for i in range(len(g)):
        while d[lo] < d[i] - np.timedelta64(10, "m"):
            lo += 1
        while hi < len(g) and d[hi] <= d[i] + np.timedelta64(10, "m"):
            hi += 1
        w = slice(lo, hi)
        ok[i] = bool(((np.abs(f[w] - f[i]) <= 1.0) & (s[w] != s[i])).any())
    return pd.Series(ok, index=g.index)


t["corr"] = pd.concat([corroborated(g) for _, g in t.groupby(["call", "band"])])
t.loc[(~t["corr"]) & (t.reason == ""), "reason"] = "uncorroborated (single skimmer)"
t["valid"] = t.reason == ""
t.to_parquet(OUT / "target_spots_raw.parquet")
scr = t.groupby(["call", "band"]).agg(raw=("valid", "size"), kept=("valid", "sum")).reset_index()
scr["dropped"] = scr.raw - scr.kept
scr.to_csv(OUT / "spot_screening.csv", index=False)
t[~t.valid][["date", "call", "band", "freq", "skimmer", "snr", "reason"]].to_csv(OUT / "spots_dropped.csv", index=False)
t = t[t.valid].drop(columns=["reason", "corr", "valid"]).reset_index(drop=True)
t.to_parquet(OUT / "target_spots.parquet")
t[["date", "call", "band", "freq", "skimmer", "de_cont", "region", "grid", "km", "zone", "snr", "wpm"]].to_csv(OUT / "target_spots.csv", index=False)

# ---------- 1. Summary per station/band ----------
def nuniq_where(cond):
    return lambda s: s[cond(t.loc[s.index])].nunique()


summ = t.groupby(["call", "band"]).agg(
    spots=("snr", "size"), skimmers=("skimmer", "nunique"),
    eu_skimmers=("skimmer", nuniq_where(lambda d: d.region == "EU")),
    ja_as_skimmers=("skimmer", nuniq_where(lambda d: d.region.isin(["JA", "AS"]))),
    median_snr=("snr", "median"), max_snr=("snr", "max"), max_km=("km", "max"),
    median_wpm=("wpm", "median")).reset_index()
summ["band"] = pd.Categorical(summ.band, BANDS)
summ["call"] = pd.Categorical(summ.call, CALLS)
summ = summ.sort_values(["call", "band"])
summ.to_csv(OUT / "station_band_summary.csv", index=False)
tot = t.groupby("call").agg(spots=("snr", "size"), skimmers=("skimmer", "nunique"),
                            eu_skimmers=("skimmer", nuniq_where(lambda d: d.region == "EU")),
                            countries_of_skimmers=("de_pfx", "nunique"), median_wpm=("wpm", "median")).reindex(CALLS)
tot.to_csv(OUT / "station_totals.csv")
reg = t.groupby(["call", "band", "region"]).skimmer.nunique().unstack(fill_value=0).reindex(columns=REGIONS, fill_value=0)
reg.to_csv(OUT / "skimmers_by_region.csv")

# ---------- 2. Band segments, active minutes, silences ----------
# Segments are built per band (a stretch of spots on one band with no gap >15 min), so SO2R alternate-CQing on
# two bands gives two overlapping segments rather than hundreds of fragments; stray 1-minute spots on another band
# make short segments of their own and are counted separately below.
segs = []
for (c, b), g in t.groupby(["call", "band"]):
    g = g.copy()
    g["gap"] = g.date.diff().dt.total_seconds() / 60
    g["seg"] = (g.gap > 15).cumsum()
    s = g.groupby("seg").agg(band=("band", "first"), start=("date", "min"), end=("date", "max"), spots=("snr", "size"),
                             run_freq=("freq", lambda x: x.round(1).mode().iloc[0]), skimmers=("skimmer", "nunique"))
    s["minutes"] = ((s.end - s.start).dt.total_seconds() / 60).round(1)
    s.insert(0, "call", c)
    segs.append(s.reset_index(drop=True))
segs = pd.concat(segs).sort_values(["call", "start"])
segs.to_csv(OUT / "band_segments.csv", index=False)
LONGSEG = segs[segs.minutes >= 5]

t["bin5"] = t.date.dt.floor("5min")
act = t.groupby(["call", "band"]).bin5.nunique().mul(5).unstack(fill_value=0).reindex(columns=BANDS, fill_value=0).reindex(CALLS)
act["total_active_min"] = t.groupby("call").bin5.nunique().mul(5)
act["total_active_h"] = (act.total_active_min / 60).round(1)
act.to_csv(OUT / "active_minutes_by_band.csv")

# silences: >30 min with no spot on any band (off time, or S&P, which RBN cannot see)
sil = []
for c, g in t.groupby("call"):
    d = pd.concat([pd.Series([START]), g.date.sort_values(), pd.Series([END])]).reset_index(drop=True)
    gap = d.diff().dt.total_seconds() / 60
    for i in np.where(gap > 30)[0]:
        sil.append(dict(call=c, start=d[i - 1], end=d[i], minutes=round(gap[i])))
sil = pd.DataFrame(sil)
sil.to_csv(OUT / "silences.csv", index=False)

# ---------- 3. Operating pattern ----------
pat = []
for c, g in t.groupby("call"):
    g = g.sort_values("date")
    m = g.assign(m=g.date.dt.floor("1min")).groupby("m").band.agg(lambda x: x.value_counts().idxmax())
    changes = int((m != m.shift()).sum() - 1)
    fr = g.assign(f=g.freq.round(0)).groupby("band").f.nunique()
    # interleaving (NYQP measure): share of spots with a spot on another band within 2 minutes
    inter = 0
    for b in g.band.unique():
        a = g[g.band == b].date.values
        o = np.sort(g[g.band != b].date.values)
        if len(o) == 0:
            continue
        i = np.searchsorted(o, a)
        dl = np.abs(a - o[np.clip(i - 1, 0, len(o) - 1)])
        dr = np.abs(o[np.clip(i, 0, len(o) - 1)] - a)
        inter += int((np.minimum(dl, dr) <= np.timedelta64(120, "s")).sum())
    mins = g.assign(m=g.date.dt.floor("1min")).groupby("m").band.nunique()
    ls = LONGSEG[LONGSEG.call == c]
    pat.append(dict(call=c, spots=len(g), band_changes=changes,
                    pct_spots_other_band_within_2min=round(100 * inter / len(g), 1),
                    pct_spotted_minutes_on_2plus_bands=round(100 * (mins >= 2).mean(), 1),
                    run_segments_5min_plus=len(ls),
                    median_segment_min=round(float(ls.minutes.median()), 0),
                    distinct_run_freqs=int(fr.sum()), median_wpm=g.wpm.median(),
                    active_h=float(act.loc[c, "total_active_h"]),
                    silent_h=round(sil[sil.call == c].minutes.sum() / 60, 1) if len(sil) else 0))
pd.DataFrame(pat).set_index("call").reindex(CALLS).to_csv(OUT / "operating_pattern.csv")

# ND7K second-band bursts: minutes where ND7K was spotted by >=2 skimmers on each of two bands.
# RBN cannot tell which transmitter (run or multiplier) produced these, or what was sent beyond the skimmer's CQ tag.
n = t[t.call == "ND7K"].assign(m=t.date.dt.floor("1min"))
mm = n.groupby(["m", "band"]).agg(skimmers=("skimmer", "nunique"), freq=("freq", "median")).reset_index()
cnt = mm[mm.skimmers >= 2].groupby("m").band.nunique()
two = mm[mm.m.isin(cnt[cnt >= 2].index) & (mm.skimmers >= 2)]
two.to_csv(OUT / "nd7k_two_band_minutes.csv", index=False)

# ---------- 4. Hourly reach ----------
t["hour"] = t.date.dt.floor("h")
reach = t.groupby(["call", "band", "hour"]).agg(
    spots=("snr", "size"), skimmers=("skimmer", "nunique"), median_snr=("snr", "median"),
    eu_skimmers=("skimmer", lambda s: s[t.loc[s.index, "region"] == "EU"].nunique()),
    ja_as_skimmers=("skimmer", lambda s: s[t.loc[s.index, "region"].isin(["JA", "AS"])].nunique())).reset_index()
reach.to_csv(OUT / "hourly_reach.csv", index=False)
reach_all = t.groupby(["call", "hour"]).agg(spots=("snr", "size"), skimmers=("skimmer", "nunique"),
                                            band=("band", lambda x: x.value_counts().idxmax())).reset_index()
reach_all.to_csv(OUT / "hourly_reach_allbands.csv", index=False)

# reach by distance (distinct skimmers per zone per band)
rz = t.groupby(["call", "band", "zone"], observed=True).skimmer.nunique().rename("skimmers").reset_index()
rz.to_csv(OUT / "reach_by_distance.csv", index=False)


# ---------- 5. Skimmer-matched SNR: pairs ----------
def pairs(a, b, tol="10min"):
    A, B = t[t.call == a], t[t.call == b]
    m = pd.merge_asof(A.sort_values("date"), B.sort_values("date")[["date", "skimmer", "band", "snr"]],
                      on="date", by=["skimmer", "band"], tolerance=pd.Timedelta(tol),
                      direction="nearest", suffixes=("", "_b")).dropna(subset=["snr_b"])
    m["pair"] = f"{a} vs {b}"
    m["d_db"] = m.snr - m.snr_b
    return m


PAIRS = [("K6LL", "K1DG"), ("K6LL", "N2IC"), ("K6LL", "ND7K"), ("ND7K", "N2IC"), ("K1DG", "N2IC"), ("K1DG", "ND7K")]
P = pd.concat([pairs(a, b) for a, b in PAIRS])
P[["pair", "date", "band", "skimmer", "region", "km", "snr", "snr_b", "d_db"]].to_csv(OUT / "paired_snr.csv", index=False)


def q(p):
    return lambda x: np.percentile(x, p)


ps = P.groupby(["pair", "band"]).agg(pairs=("d_db", "size"), skimmers=("skimmer", "nunique"),
                                     median_db=("d_db", "median"), mean_db=("d_db", "mean"),
                                     p25=("d_db", q(25)), p75=("d_db", q(75))).reset_index()
ps = ps[ps.pairs >= 10]
ps.to_csv(OUT / "paired_snr_summary.csv", index=False)
pr = P.groupby(["pair", "band", "region"]).agg(pairs=("d_db", "size"), skimmers=("skimmer", "nunique"),
                                               median_db=("d_db", "median")).reset_index()
pr = pr[pr.pairs >= 10]
pr.to_csv(OUT / "paired_snr_by_region.csv", index=False)
# hourly paired difference on 15 m (diurnal shape of the advantage)
P["hour"] = P.date.dt.floor("h")
ph = P[P.band == "15m"].groupby(["pair", "hour"]).agg(pairs=("d_db", "size"), median_db=("d_db", "median")).reset_index()
ph[ph.pairs >= 8].to_csv(OUT / "paired_snr_15m_hourly.csv", index=False)


# ---------- 6. Fixed-effects model ----------
# snr = station + skimmer + 2-hour block, per band (and per receive region on the busiest bands). Reference N2IC.
def fe_fit(d, ref="N2IC"):
    ok = d.groupby("skimmer").call.nunique()
    d = d[d.skimmer.isin(ok[ok >= 2].index)]
    if d.call.nunique() < 2 or ref not in set(d.call):
        return []
    calls = [c for c in CALLS if c != ref and c in set(d.call)]
    Xc = np.column_stack([(d.call == c).astype(float) for c in calls])
    Xs = pd.get_dummies(d.skimmer, drop_first=True).astype(float).values
    Xh = pd.get_dummies(d.blk, drop_first=True).astype(float).values
    A = np.column_stack([np.ones(len(d)), Xc, Xs, Xh])
    beta, *_ = np.linalg.lstsq(A, d.snr.values.astype(float), rcond=None)
    resid = d.snr.values - A @ beta
    dof = len(d) - np.linalg.matrix_rank(A)
    cov = (resid ** 2).sum() / dof * np.linalg.pinv(A.T @ A)
    return [dict(station=c, vs=ref, spots_used=len(d), skimmers_used=d.skimmer.nunique(),
                 n_station_spots=int((d.call == c).sum()), n_ref_spots=int((d.call == ref).sum()),
                 db=round(beta[i], 1), se_db=round(float(np.sqrt(cov[i, i])), 1))
            for i, c in enumerate(calls, start=1)]


t["blk"] = t.date.dt.floor("2h").astype(str)
rows = []
for band in BANDS:
    for r in fe_fit(t[t.band == band]):
        rows.append(dict(band=band, rx_region="all", **r))
    for rg in ["EU", "NA-E", "NA-W", "JA", "SA"]:
        for r in fe_fit(t[(t.band == band) & (t.region == rg)]):
            if r["n_station_spots"] >= 30 and r["n_ref_spots"] >= 30:
                rows.append(dict(band=band, rx_region=rg, **r))
fe = pd.DataFrame(rows)
fe.to_csv(OUT / "fixed_effects_snr.csv", index=False)
# 15 m with K1DG as the reference too (SB15 head-to-head)
rows = []
for rg in ["all", "EU", "NA-E", "NA-W", "JA", "SA"]:
    d = t[(t.band == "15m") & ((t.region == rg) if rg != "all" else True)]
    for r in fe_fit(d, ref="K1DG"):
        if rg == "all" or (r["n_station_spots"] >= 30 and r["n_ref_spots"] >= 30):
            rows.append(dict(band="15m", rx_region=rg, **r))
pd.DataFrame(rows).to_csv(OUT / "fixed_effects_15m_vs_k1dg.csv", index=False)

# ---------- 7. Decode-floor check ----------
allcw = pd.read_parquet(ROOT / "work/rbn_cw_window.parquet", columns=["skimmer", "band", "snr", "call", "dx_cont", "de_cont", "mode", "date", "dx_pfx"])
for c in ["skimmer", "band"]:
    allcw[c] = allcw[c].astype(str)
floor = allcw.groupby(["skimmer", "band"]).snr.quantile(0.02).rename("floor").reset_index()
tf = t.merge(floor, on=["skimmer", "band"], how="left")
tf["near_floor"] = tf.snr <= tf.floor + 3
thr = tf.groupby(["call", "band"]).near_floor.mean().mul(100).round(0).unstack().reindex(columns=BANDS).reindex(CALLS)
thr.to_csv(OUT / "pct_spots_within_3db_of_floor.csv")

# ---------- 8. Run-frequency choice ----------
rf = t.assign(f=t.freq.round(0)).groupby(["call", "band", "f"]).size().rename("spots").reset_index()
rf = rf.sort_values(["call", "band", "spots"], ascending=[True, True, False])
rf.to_csv(OUT / "run_frequencies.csv", index=False)

# ---------- 9. Contest-wide conditions ----------
allcw["hour"] = allcw.date.dt.floor("h")
cq = allcw[(allcw["mode"].astype(str) == "CQ") & allcw.band.isin(BANDS)]
na_eu = cq[(cq.dx_cont.astype(str) == "NA") & (cq.de_cont.astype(str) == "EU")]
cond = na_eu.groupby(["hour", "band"]).agg(na_calls_heard_in_eu=("call", "nunique"), na_to_eu_spots=("snr", "size"),
                                           na_to_eu_median_snr=("snr", "median")).reset_index()
nas = cq[cq.de_cont.astype(str) == "NA"].groupby(["hour", "band"]).skimmer.nunique().rename("na_skimmers_active").reset_index()
eus = cq[cq.de_cont.astype(str) == "EU"].groupby(["hour", "band"]).skimmer.nunique().rename("eu_skimmers_active").reset_index()
cond = cond.merge(nas, on=["hour", "band"], how="outer").merge(eus, on=["hour", "band"], how="outer")
cond.to_csv(OUT / "conditions_hourly.csv", index=False)
# How many EU skimmers were listening each hour vs how many heard each station (share of available EU ears)
share = reach.merge(eus, on=["hour", "band"], how="left")
share["eu_share_pct"] = (100 * share.eu_skimmers / share.eu_skimmers_active).round(1)
share.to_csv(OUT / "hourly_eu_share.csv", index=False)

kp_rows = []
for line in (ROOT / "work/ext/kp.txt").read_text().splitlines():
    if line.startswith(("2026 11 27", "2026 11 28", "2026 11 29")):
        p = line.split()
        day = pd.Timestamp(f"{p[0]}-{p[1]}-{p[2]}")
        for i in range(8):
            kp_rows.append(dict(start=day + pd.Timedelta(hours=3 * i), kp=float(p[7 + i]), ap=int(p[15 + i]),
                                daily_ap=int(p[23]), sunspot_number=int(p[24]), f107_obs=float(p[25])))
pd.DataFrame(kp_rows).to_csv(OUT / "geomagnetic.csv", index=False)

# ---------- 10. KW7MM's own skimmers (co-location check for K6LL) ----------
raw = pd.read_parquet(OUT / "target_spots_raw.parquet")
kw = raw[raw.skimmer.str.startswith("KW7MM")]
kwt = kw.groupby(["skimmer", "call", "band"]).agg(spots=("snr", "size"), median_snr=("snr", "median")).reset_index()
kwt.to_csv(OUT / "kw7mm_skimmers.csv", index=False)
kwall = allcw[allcw.skimmer.str.startswith("KW7MM")].groupby("skimmer").agg(spots=("snr", "size"),
                                                                              bands=("band", lambda x: ", ".join(sorted(set(x)))))
kwall.to_csv(OUT / "kw7mm_skimmer_activity.csv")

pd.DataFrame([dict(call=c, lat=LOC[c][0], lon=LOC[c][1], source=LOC_NOTE[c]) for c in CALLS]).to_csv(OUT / "station_locations.csv", index=False)

print(scr.to_string())
print(tot.to_string())
print(act.to_string())
print(pd.DataFrame(pat).to_string())
print(fe[fe.rx_region == "all"].to_string())
print(pd.read_csv(OUT / "fixed_effects_15m_vs_k1dg.csv").to_string())
print(ps.to_string())
print(thr.to_string())
print(kwt.to_string())
print(kwall.to_string())
print(sil.groupby("call").minutes.agg(["count", "sum"]))
print(two.groupby("m").size().shape[0], "ND7K two-band minutes")
