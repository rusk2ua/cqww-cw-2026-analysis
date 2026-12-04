"""Load raw RBN CSVs, keep CW spots in the CQWW CW 2026 window, save parquet (all spots + target spots)."""
import pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "raw-rbn-data"
CALLS = ["K6LL", "ND7K", "N2IC", "K1DG"]
START, END = pd.Timestamp("2026-11-28 00:00"), pd.Timestamp("2026-11-30 00:00")

cols = ["callsign", "de_pfx", "de_cont", "freq", "band", "dx", "dx_pfx", "dx_cont", "mode", "db", "date", "speed", "tx_mode"]
dfs = []
for f in sorted(RAW.glob("2026112*.csv")):
    d = pd.read_csv(f, usecols=cols, dtype={c: "string" for c in ["callsign", "de_pfx", "de_cont", "band", "dx", "dx_pfx", "dx_cont", "mode", "tx_mode"]},
                    on_bad_lines="skip", low_memory=False, keep_default_na=False, na_values={"db": [""], "speed": [""], "freq": [""]})
    d = d[d.tx_mode == "CW"]
    dfs.append(d)
    print(f.name, len(d), "CW rows")
df = pd.concat(dfs, ignore_index=True)
df["date"] = pd.to_datetime(df["date"], errors="coerce")
df = df[(df.date >= START) & (df.date < END)]
df = df.rename(columns={"callsign": "skimmer", "dx": "call", "db": "snr", "speed": "wpm"})
for c in ["skimmer", "de_pfx", "de_cont", "band", "call", "dx_pfx", "dx_cont", "mode"]:
    df[c] = df[c].astype("category")
df = df.drop(columns="tx_mode")
df.to_parquet(ROOT / "work/rbn_cw_window.parquet")

# Target spots: exact calls only. Portable variants (N2IC/1, ND7K/7, ND7K/M ...) are skimmer busts or
# other operators and are reported separately, not merged.
t = df[df.call.isin(CALLS)].copy()
t["call"] = t.call.astype(str)
t.to_parquet(ROOT / "work/rbn_targets.parquet")
var = df[df.call.astype(str).str.match(r"^(K6LL|ND7K|N2IC|K1DG)/")]
var.groupby(["call", "band"], observed=True).size().rename("spots").reset_index().query("spots>0").to_csv(ROOT / "work/out/variant_calls.csv", index=False)
print(len(df), "window CW spots;", len(t), "target spots")
print(t.groupby(["call", "band"]).size().unstack(fill_value=0))
