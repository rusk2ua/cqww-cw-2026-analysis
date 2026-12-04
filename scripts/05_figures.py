"""Charts for the CQWW CW 2026 RBN comparison. Reads work/out tables, writes report/figures/*.png."""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "work/out"
FIG = ROOT / "report/figures"
FIG.mkdir(parents=True, exist_ok=True)

# Categorical slots 1-4 of the validated reference palette (adjacent-pair safe; aqua/yellow below 3:1 on the
# light surface, so every multi-series chart carries direct labels and the workbook carries the numbers).
COL = {"N2IC": "#2a78d6", "ND7K": "#eb6834", "K6LL": "#1baf7a", "K1DG": "#eda100"}
INK, INK2, MUTED, GRID, SURF = "#0b0b0b", "#52514e", "#8a8984", "#e6e5e0", "#fcfcfb"
NEUTRAL = "#a9a8a2"
CALLS = ["N2IC", "ND7K", "K6LL", "K1DG"]
DESC = {"N2IC": "N2IC · NM · SOAB", "ND7K": "ND7K · AZ · M/S", "K6LL": "K6LL · AZ (KW7MM stn) · SB15", "K1DG": "K1DG · NH · SB15"}
BANDS = ["160m", "80m", "40m", "20m", "15m", "10m"]
START, END = pd.Timestamp("2026-11-28 00:00"), pd.Timestamp("2026-11-30 00:00")

plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": INK, "axes.titlelocation": "left",
    "legend.frameon": False, "legend.fontsize": 8.5, "lines.linewidth": 2,
})


def utc_axis(ax, every=4):
    ax.set_xlim(START, END)
    ax.xaxis.set_major_locator(mdates.HourLocator(byhour=range(0, 24, every)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H"))
    ax.axvline(pd.Timestamp("2026-11-29"), color=MUTED, lw=0.8, ls=(0, (2, 2)))


def save(fig, name):
    fig.savefig(FIG / name, dpi=200, bbox_inches="tight")
    plt.close(fig)


def title(fig, text, sub=None):
    fig.suptitle(text, x=0.01, ha="left", fontsize=11, fontweight="bold", color=INK)


def end_label(ax, x, y, text, color_ink=INK2, dy=0):
    ax.annotate(text, (x, y), xytext=(4, dy), textcoords="offset points", va="center", fontsize=8, color=color_ink)


t = pd.read_parquet(OUT / "target_spots.parquet")

# ---------- F1: operating timeline ----------
fig, axes = plt.subplots(4, 1, figsize=(7.4, 7.2), sharex=True)
ylev = {b: i for i, b in enumerate(reversed(BANDS))}
rng = np.random.default_rng(1)
for ax, c in zip(axes, CALLS):
    g = t[t.call == c]
    y = g.band.map(ylev) + rng.uniform(-0.22, 0.22, len(g))
    ax.scatter(g.date, y, s=3, color=COL[c], alpha=0.35, lw=0)
    ax.set_yticks(range(6)); ax.set_yticklabels(list(reversed(BANDS)), fontsize=7.5)
    ax.set_ylim(-0.6, 5.6)
    ax.grid(axis="y", alpha=0.4)
    ax.set_title(f"{DESC[c]}  ·  {len(g):,} spots", fontsize=9.5)
    utc_axis(ax)
axes[-1].set_xlabel("UTC hour, 28–29 November 2026 (dashed line = 0000Z 29 Nov)")
title(fig, "When and on which band each station was heard calling CQ: every validated RBN spot")
fig.tight_layout()
save(fig, "f1_timeline.png")

# ---------- F2: active hours by band ----------
act = pd.read_csv(OUT / "active_minutes_by_band.csv", index_col=0)
fig, ax = plt.subplots(figsize=(7.2, 3.2))
w = 0.2
x = np.arange(len(BANDS))
for i, c in enumerate(CALLS):
    v = act.loc[c, BANDS].values / 60
    bars = ax.bar(x + (i - 1.5) * w, v, w * 0.9, color=COL[c], label=f"{c} ({act.loc[c, 'total_active_h']:.1f} h total)")
    for xi, vi in zip(x + (i - 1.5) * w, v):
        if vi >= 1:
            ax.text(xi, vi + 0.3, f"{vi:.0f}", ha="center", fontsize=6.5, color=INK2)
ax.set_xticks(x); ax.set_xticklabels(BANDS)
ax.set_ylabel("hours with RBN spots")
ax.grid(axis="x", visible=False)
ax.legend(ncol=2, loc="upper left")
title(fig, "CQ time by band: hours containing at least one RBN spot (5-minute bins)")
fig.tight_layout()
save(fig, "f2_active_hours.png")

# ---------- F3: distinct skimmers per hour, all bands ----------
ra = pd.read_csv(OUT / "hourly_reach_allbands.csv", parse_dates=["hour"])
fig, ax = plt.subplots(figsize=(7.4, 3.4))
for c in CALLS:
    g = ra[ra.call == c].set_index("hour").reindex(pd.date_range(START, END - pd.Timedelta("1h"), freq="h"))
    ax.plot(g.index + pd.Timedelta("30min"), g.skimmers, color=COL[c], lw=1.6)
    last = g.skimmers.last_valid_index()
for c, dy in zip(CALLS, [0, 0, 0, 0]):
    g = ra[ra.call == c]
    i = g.skimmers.idxmax()
    ax.annotate(c, (g.loc[i, "hour"] + pd.Timedelta("30min"), g.loc[i, "skimmers"]), xytext=(0, 5), textcoords="offset points",
                ha="center", fontsize=8, color=INK, fontweight="bold")
utc_axis(ax)
ax.set_ylabel("distinct skimmers per hour")
ax.set_xlabel("UTC hour")
title(fig, "How many skimmers heard each station, hour by hour (all bands)")
fig.tight_layout()
save(fig, "f3_hourly_skimmers.png")

# ---------- F4: 15 m EU reach and share of EU skimmers ----------
sh = pd.read_csv(OUT / "hourly_eu_share.csv", parse_dates=["hour"])
s15 = sh[sh.band == "15m"]
fig, axes = plt.subplots(2, 1, figsize=(7.4, 5.0), sharex=True)
for c in CALLS:
    g = s15[s15.call == c].set_index("hour").reindex(pd.date_range(START, END - pd.Timedelta("1h"), freq="h"))
    axes[0].plot(g.index + pd.Timedelta("30min"), g.eu_skimmers, color=COL[c], lw=1.6, label=c)
    axes[1].plot(g.index + pd.Timedelta("30min"), g.eu_share_pct, color=COL[c], lw=1.6, label=c)
axes[0].set_ylabel("EU skimmers hearing station")
axes[1].set_ylabel("% of EU 15 m skimmers active")
axes[0].set_title("15 m: distinct European skimmers per hour", fontsize=9.5)
axes[1].set_title("15 m: same, as a share of all European skimmers reporting on 15 m that hour", fontsize=9.5)
for ax in axes:
    utc_axis(ax, every=2)
    ax.set_xlim(pd.Timestamp("2026-11-28 10:00"), pd.Timestamp("2026-11-29 20:00"))
axes[0].legend(ncol=4, loc="upper right")
axes[1].set_xlabel("UTC hour (only 1000Z 28 Nov – 2000Z 29 Nov shown; 15 m to Europe was closed outside it)")
title(fig, "The 15 m opening to Europe, station by station")
fig.tight_layout()
save(fig, "f4_15m_eu.png")

# ---------- F5: fixed-effects SNR vs N2IC by band ----------
fe = pd.read_csv(OUT / "fixed_effects_snr.csv")
fa = fe[fe.rx_region == "all"]
fig, ax = plt.subplots(figsize=(7.2, 3.4))
order = [(b, s) for b in BANDS for s in ["ND7K", "K6LL", "K1DG"] if ((fa.band == b) & (fa.station == s) & (fa.n_station_spots >= 50)).any()]
for i, (b, s) in enumerate(order):
    r = fa[(fa.band == b) & (fa.station == s)].iloc[0]
    ax.errorbar(r.db, i, xerr=1.96 * r.se_db, fmt="o", color=COL[s], ms=7, capsize=3, lw=1.5)
    ax.text(8.2, i, f"{r.db:+.1f} ± {1.96 * r.se_db:.1f} dB   n={r.n_station_spots:,}", va="center", fontsize=7.5, color=INK2)
ax.set_yticks(range(len(order)))
ax.set_yticklabels([f"{b}  {s}" for b, s in order])
ax.invert_yaxis()
ax.axvline(0, color=INK2, lw=1)
ax.set_xlabel("dB relative to N2IC (same skimmer, same 2-hour block); bars = 95% interval")
ax.set_xlim(-5, 12.5)
ax.set_xticks(range(-4, 8, 2))
title(fig, "Signal strength vs N2IC at the same skimmers, all receivers pooled (160 m omitted: 11 spots)")
fig.tight_layout()
save(fig, "f5_fixed_effects.png")

# ---------- F6: 15 m by receive region, vs N2IC ----------
REG = ["EU", "JA", "SA", "NA-E", "NA-W"]
f15 = fe[(fe.band == "15m") & (fe.rx_region.isin(REG))]
fig, axes = plt.subplots(1, len(REG), figsize=(7.4, 2.6), sharey=True)
for ax, rg in zip(axes, REG):
    d = f15[f15.rx_region == rg].set_index("station")
    for j, s in enumerate(["ND7K", "K6LL", "K1DG"]):
        if s in d.index:
            r = d.loc[s]
            ax.errorbar(j, r.db, yerr=1.96 * r.se_db, fmt="o", color=COL[s], ms=6, capsize=2.5, lw=1.4)
            ax.annotate(f"{r.db:+.1f}", (j, r.db), xytext=(6, 0), textcoords="offset points", va="center", fontsize=7, color=INK2)
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xticks(range(3)); ax.set_xticklabels(["ND7K", "K6LL", "K1DG"], fontsize=7, rotation=0)
    ax.set_xlim(-0.6, 2.8)
    ax.set_title(rg, fontsize=9)
    ax.grid(axis="x", visible=False)
axes[0].set_ylabel("dB vs N2IC")
title(fig, "15 m signal vs N2IC, split by where the skimmer is")
fig.tight_layout()
save(fig, "f6_15m_by_region.png")

# ---------- F7: conditions: Kp and NA->EU calls heard ----------
kp = pd.read_csv(OUT / "geomagnetic.csv", parse_dates=["start"])
kp = kp[(kp.start >= START) & (kp.start < END)]
cond = pd.read_csv(OUT / "conditions_hourly.csv", parse_dates=["hour"])
fig, axes = plt.subplots(2, 1, figsize=(7.4, 4.4), sharex=True, gridspec_kw={"height_ratios": [1, 1.6]})
axes[0].bar(kp.start + pd.Timedelta("90min"), kp.kp, width=pd.Timedelta("170min"), color=NEUTRAL)
for _, r in kp.iterrows():
    axes[0].text(r.start + pd.Timedelta("90min"), r.kp + 0.1, f"{r.kp:.1f}", ha="center", fontsize=6.5, color=INK2)
axes[0].set_ylabel("Kp"); axes[0].set_ylim(0, 6)
axes[0].set_title("Planetary Kp (GFZ Potsdam, 3-hourly)", fontsize=9.5)
# band lines use palette slots 5-8 so they never share a colour with a station
BC = {"40m": "#e87ba4", "20m": "#008300", "15m": "#6250d6", "10m": "#e34948"}
for b, col in BC.items():
    g = cond[cond.band == b].set_index("hour").reindex(pd.date_range(START, END - pd.Timedelta("1h"), freq="h"))
    axes[1].plot(g.index + pd.Timedelta("30min"), g.na_calls_heard_in_eu, color=col, lw=1.5)
    i = g.na_calls_heard_in_eu.idxmax()
    axes[1].annotate(b, (i + pd.Timedelta("30min"), g.na_calls_heard_in_eu.max()), xytext=(0, 4), textcoords="offset points",
                     ha="center", fontsize=8, fontweight="bold", color=INK)
axes[1].set_ylabel("NA calls CQing heard in EU")
axes[1].set_title("Contest-wide: distinct North American calls spotted calling CQ by European skimmers, per hour", fontsize=9.5)
for ax in axes:
    utc_axis(ax)
axes[1].set_xlabel("UTC hour")
title(fig, "Conditions: geomagnetic activity and the North America → Europe path")
fig.tight_layout()
save(fig, "f7_conditions.png")

# ---------- F8: reach by distance ----------
rz = pd.read_csv(OUT / "reach_by_distance.csv")
ZLAB = ["<1000 km", "1000–3000 km", "3000–6000 km", "6000–9000 km", ">9000 km"]
fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.9), sharey=True)
for ax, band, calls in [(axes[0], "15m", CALLS), (axes[1], "40m", ["N2IC", "ND7K"])]:
    d = rz[rz.band == band]
    w = 0.8 / len(calls)
    for i, c in enumerate(calls):
        v = d[d.call == c].set_index("zone").reindex(ZLAB).skimmers.fillna(0).values
        xs = np.arange(len(ZLAB)) + (i - (len(calls) - 1) / 2) * w
        ax.bar(xs, v, w * 0.9, color=COL[c], label=c)
    ax.set_xticks(range(len(ZLAB))); ax.set_xticklabels([z.replace(" km", "") for z in ZLAB], fontsize=7)
    ax.set_title(f"{band}", fontsize=9.5)
    ax.grid(axis="x", visible=False)
    ax.legend(fontsize=7.5)
axes[0].set_ylabel("distinct skimmers (whole contest)")
axes[0].set_xlabel("skimmer distance from station, km"); axes[1].set_xlabel("skimmer distance from station, km")
title(fig, "Reach by distance: how many different skimmers heard each station")
fig.tight_layout()
save(fig, "f8_reach_distance.png")

# ---------- F9: 15 m paired difference by hour ----------
ph = pd.read_csv(OUT / "paired_snr_15m_hourly.csv", parse_dates=["hour"])
fig, ax = plt.subplots(figsize=(7.4, 3.2))
PC = {"K6LL vs K1DG": COL["K1DG"], "K6LL vs ND7K": COL["ND7K"], "K6LL vs N2IC": COL["N2IC"]}
for p, col in PC.items():
    g = ph[ph.pair == p].set_index("hour").reindex(pd.date_range(START, END - pd.Timedelta("1h"), freq="h"))
    ax.plot(g.index + pd.Timedelta("30min"), g.median_db, color=col, lw=1.6, marker="o", ms=3, label=p)
ax.axhline(0, color=INK2, lw=1)
utc_axis(ax, every=2)
ax.set_xlim(pd.Timestamp("2026-11-28 12:00"), pd.Timestamp("2026-11-30 03:00"))
ax.set_ylabel("median paired dB (K6LL minus other)")
ax.legend(loc="upper center", ncol=3)
ax.set_ylim(-8, 24)
ax.set_xlabel("UTC hour (hours with at least 8 pairs)")
title(fig, "15 m: K6LL's margin over each station, hour by hour (same skimmer, within 10 min)")
fig.tight_layout()
save(fig, "f9_15m_paired_hourly.png")
print("figures written:", sorted(p.name for p in FIG.glob("*.png")))
