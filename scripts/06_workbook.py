"""Build report/CQWW2026_CW_RBN_Comparison_Tables.xlsx from work/out tables."""
import pathlib
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "work/out"
XL = ROOT / "report/CQWW2026_CW_RBN_Comparison_Tables.xlsx"

sheets = [
    ("Station_Totals", "station_totals.csv", "Validated spots, distinct skimmers, European skimmers, countries (skimmer prefixes) and median CW speed per station."),
    ("Station_Band_Summary", "station_band_summary.csv", "Spots, distinct skimmers, EU and Asian skimmers, SNR, maximum distance and CW speed per station and band."),
    ("Skimmers_by_Region", "skimmers_by_region.csv", "Distinct skimmers per station and band by receive region (EU; NA east/west of 100°W; JA; rest of Asia; SA; OC; AF)."),
    ("SNR_Model", "fixed_effects_snr.csv", "Skimmer- and time-matched signal comparison vs N2IC (fixed-effects regression), per band, all receivers and per receive region. db = station minus N2IC; se_db = standard error."),
    ("SNR_Model_15m_vs_K1DG", "fixed_effects_15m_vs_k1dg.csv", "Same model on 15 m with K1DG as the reference: the single-band 15 m head-to-head."),
    ("Paired_SNR_Summary", "paired_snr_summary.csv", "Direct pairs: same skimmer, same band, spots within ±10 min. Median and quartiles of (first station minus second), in dB. Pairs with at least 10 matches."),
    ("Paired_SNR_by_Region", "paired_snr_by_region.csv", "Paired differences split by receive region (at least 10 pairs)."),
    ("Paired_15m_Hourly", "paired_snr_15m_hourly.csv", "15 m paired median difference per hour (hours with at least 8 pairs)."),
    ("Near_Floor", "pct_spots_within_3db_of_floor.csv", "% of each station's spots within 3 dB of the skimmer's decode floor (2nd-percentile SNR of everything that skimmer heard on that band). High = often barely decodable."),
    ("Operating_Pattern", "operating_pattern.csv", "Band changes, interleaving (spot on another band within 2 min), minutes spotted on 2+ bands, run segments of 5+ min, distinct run frequencies, CW speed, hours with spots, hours of silence."),
    ("Active_Minutes", "active_minutes_by_band.csv", "Minutes with at least one RBN spot (5-minute bins), per band: a proxy for time spent calling CQ."),
    ("Silences", "silences.csv", "Every gap of more than 30 minutes with no spot on any band: off time or search-and-pounce (RBN cannot tell them apart)."),
    ("Band_Segments", "band_segments.csv", "Every continuous stretch on one band (new segment after a >15 min gap on that band). SO2R gives overlapping segments on two bands."),
    ("ND7K_Two_Band_Minutes", "nd7k_two_band_minutes.csv", "Minutes in which ND7K was spotted by 2+ skimmers on each of two bands. RBN cannot say which transmitter sent these or why; the log would settle it."),
    ("Hourly_Reach", "hourly_reach.csv", "Per station, band and hour: spots, distinct skimmers, EU and Asian skimmers, median SNR."),
    ("Hourly_EU_Share", "hourly_eu_share.csv", "Hourly reach plus the number of EU skimmers active on that band; eu_share_pct = share of active EU skimmers that heard the station."),
    ("Hourly_Reach_AllBands", "hourly_reach_allbands.csv", "Distinct skimmers per hour, all bands, with the busiest band that hour."),
    ("Reach_by_Distance", "reach_by_distance.csv", "Distinct skimmers per station, band and distance zone from the station."),
    ("Run_Frequencies", "run_frequencies.csv", "Spots per station per band per (rounded) frequency."),
    ("Conditions_Hourly", "conditions_hourly.csv", "Contest-wide RBN: distinct NA calls calling CQ heard in EU, NA-to-EU spots and median SNR, NA and EU skimmers active, per hour and band."),
    ("Geomagnetic", "geomagnetic.csv", "GFZ Potsdam 3-hourly Kp/ap, daily Ap, sunspot number and observed F10.7, 27–29 Nov 2026."),
    ("KW7MM_Skimmers", "kw7mm_skimmers.csv", "What KW7MM's own three skimmers heard of the four stations (they never reported K6LL, consistent with K6LL transmitting from the same site)."),
    ("KW7MM_Skimmer_Activity", "kw7mm_skimmer_activity.csv", "Total spots and bands of the KW7MM skimmers during the contest."),
    ("Spot_Screening", "spot_screening.csv", "Raw vs kept spots per station and band after screening (contest bands only; 15 m only for the SB15 entries; corroborated by a second skimmer within ±1 kHz and ±10 min)."),
    ("Spots_Dropped", "spots_dropped.csv", "Every spot removed by screening, with the reason."),
    ("Variant_Calls", "variant_calls.csv", "Spots of portable/suffixed variants (N2IC/1, ND7K/7 ...), not merged into the analysis."),
    ("Station_Locations", "station_locations.csv", "Station positions used for distances, with their source."),
    ("Paired_SNR_Detail", "paired_snr.csv", "Every matched pair used in the paired comparison."),
    ("Target_Spots", "target_spots.csv", "All validated CW RBN spots of the four stations, 0000Z 28 Nov to 2359Z 29 Nov 2026, with skimmer region, grid and distance."),
]

notes = pd.DataFrame({"Notes": [
    "CQ World Wide DX Contest, CW, 28–29 November 2026 (0000Z Saturday to 2359Z Sunday). RBN comparison of N2IC (NM), ND7K (AZ), K6LL (AZ) and K1DG (NH).",
    "N2IC: single operator, all band. ND7K: multi-operator single transmitter. K1DG and K6LL: single operator; their spots are 99.9% on 15 m, so both are treated as single-band 15 m (inferred from RBN, not confirmed).",
    "K6LL operated remotely from the KW7MM station in Arizona (per messages to K2UA). No transmit spots exist for KW7MM; KW7MM's three skimmers ran on 15 m and never reported K6LL.",
    "Source: RBN raw daily files 20261128 and 20261129, CW spots only. No logs were used. All stations are assumed to have run 1500 W, so no power correction is applied.",
    "SNR is the skimmer's reported signal-to-noise ratio in dB. Only transmitted signals are measured; receive performance and search-and-pounce are invisible to the RBN.",
    "Skimmer locations: RBN node list (reversebeacon.net), fetched 4 Dec 2026; ~95% of spots come from skimmers with a known grid. Regions use skimmer continent; NA is split at 100°W.",
    "Station positions: ND7K and K6LL from the grids of the ND7K and KW7MM RBN nodes; N2IC (NM) and K1DG (NH) are approximate. Positions only affect distance bins.",
]})

with pd.ExcelWriter(XL, engine="openpyxl") as xw:
    notes.to_excel(xw, sheet_name="README", index=False, startrow=0)
    pd.DataFrame({"Sheet": [s[0] for s in sheets], "Contents": [s[2] for s in sheets]}).to_excel(
        xw, sheet_name="README", index=False, startrow=len(notes) + 2)
    for name, f, _ in sheets:
        df = pd.read_csv(OUT / f)
        df.to_excel(xw, sheet_name=name, index=False)
    wb = xw.book
    hdr = PatternFill("solid", fgColor="E8EEF8")
    for ws in wb.worksheets:
        for row in ws.iter_rows(min_row=1, max_row=1):
            for c in row:
                c.font = Font(bold=True); c.fill = hdr
        if ws.title == "README":
            for c in ws[len(notes) + 3]:
                c.font = Font(bold=True); c.fill = hdr
            ws.column_dimensions["A"].width = 26
            ws.column_dimensions["B"].width = 120
            for r in ws.iter_rows():
                for c in r:
                    c.alignment = Alignment(wrap_text=True, vertical="top")
            continue
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for i, col in enumerate(ws.iter_cols(min_row=1, max_row=min(ws.max_row, 200)), start=1):
            w = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            ws.column_dimensions[get_column_letter(i)].width = min(max(10, w + 2), 40)
print("wrote", XL)
