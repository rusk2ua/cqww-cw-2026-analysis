"""Build report/CQWW2026_CW_RBN_Comparison.docx (RBN-only comparison of N2IC, ND7K, K6LL, K1DG)."""
import pathlib
import numpy as np
import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "work/out"
FIG = ROOT / "report/figures"
DOC = ROOT / "report/CQWW2026_CW_RBN_Comparison.docx"

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GREY = RGBColor(0x52, 0x51, 0x4E)

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for m in ("left_margin", "right_margin"):
    setattr(sec, m, Inches(1))
sec.top_margin = sec.bottom_margin = Inches(0.9)

st = doc.styles
st["Normal"].font.name = "Calibri"
st["Normal"].font.size = Pt(10.5)
st["Normal"].paragraph_format.space_after = Pt(6)
st["Normal"].paragraph_format.line_spacing = 1.1
for lvl, size in ((1, 15), (2, 12.5), (3, 11)):
    h = st[f"Heading {lvl}"]
    h.font.name = "Calibri"; h.font.size = Pt(size); h.font.bold = True; h.font.color.rgb = NAVY
    h.paragraph_format.space_before = Pt(14 if lvl == 1 else 10); h.paragraph_format.space_after = Pt(4)
    h.paragraph_format.keep_with_next = True
    rpr = h.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), "Calibri")
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rf.get(qn(a)) is not None:
            del rf.attrib[qn(a)]


def para(text="", bold_lead=None, style=None, size=None, italic=False, color=None, align=None, after=None):
    p = doc.add_paragraph(style=style)
    if bold_lead:
        r = p.add_run(bold_lead); r.bold = True
        if size: r.font.size = Pt(size)
    r = p.add_run(text)
    r.italic = italic
    if size: r.font.size = Pt(size)
    if color: r.font.color.rgb = color
    if align: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return p


def bullet(text, bold_lead=None):
    p = para(text, bold_lead=bold_lead, style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    return p


FIGNO = [0]


def figure(name, caption, width=6.5):
    FIGNO[0] += 1
    doc.add_picture(str(FIG / name), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    p = para(f"Figure {FIGNO[0]}. {caption}", size=9, italic=True, color=GREY, after=10)
    return p


def shade(cell, hexfill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexfill)
    tcPr.append(shd)


def table(rows, header, widths, size=9, first_col_bold=False):
    tb = doc.add_table(rows=1, cols=len(header))
    tb.style = "Table Grid"
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = tb.rows[0].cells[i]; c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size)
        shade(c, "E8EEF8")
    for row in rows:
        cells = tb.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
            if first_col_bold and i == 0: r.bold = True
    for j, row in enumerate(tb.rows):
        for i, w in enumerate(widths):
            row.cells[i].width = Inches(w)
            row.cells[i].paragraphs[0].paragraph_format.space_after = Pt(1)
            # keep the table on one page
            for pp in row.cells[i].paragraphs:
                pp.paragraph_format.keep_with_next = j < len(tb.rows) - 1
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return tb


def callout(title, lines):
    tb = doc.add_table(rows=1, cols=1)
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = tb.rows[0].cells[0]; c.width = Inches(6.5)
    shade(c, "F3F1EA")
    p = c.paragraphs[0]; r = p.add_run(title); r.bold = True; r.font.color.rgb = NAVY
    for ln in lines:
        q = c.add_paragraph(); q.paragraph_format.space_after = Pt(3)
        rr = q.add_run(ln); rr.font.size = Pt(9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)



# ================= data =================
CALLS = ["N2IC", "ND7K", "K6LL", "K1DG"]
BANDS = ["160m", "80m", "40m", "20m", "15m", "10m"]
fe = pd.read_csv(OUT / "fixed_effects_snr.csv")
fk = pd.read_csv(OUT / "fixed_effects_15m_vs_k1dg.csv")
ps = pd.read_csv(OUT / "paired_snr_summary.csv")
pr = pd.read_csv(OUT / "paired_snr_by_region.csv")
summ = pd.read_csv(OUT / "station_band_summary.csv")
tot = pd.read_csv(OUT / "station_totals.csv", index_col=0)
act = pd.read_csv(OUT / "active_minutes_by_band.csv", index_col=0)
pat = pd.read_csv(OUT / "operating_pattern.csv", index_col=0)
sil = pd.read_csv(OUT / "silences.csv", parse_dates=["start", "end"])
floor = pd.read_csv(OUT / "pct_spots_within_3db_of_floor.csv", index_col=0)
scr = pd.read_csv(OUT / "spot_screening.csv")
kp = pd.read_csv(OUT / "geomagnetic.csv", parse_dates=["start"])
kp = kp[kp.start >= "2026-11-28"]
two = pd.read_csv(OUT / "nd7k_two_band_minutes.csv", parse_dates=["m"])
kw = pd.read_csv(OUT / "kw7mm_skimmers.csv")
reach = pd.read_csv(OUT / "hourly_reach.csv", parse_dates=["hour"])
reg = pd.read_csv(OUT / "skimmers_by_region.csv")
rf = pd.read_csv(OUT / "run_frequencies.csv")


def F(band, st, rg="all"):
    r = fe[(fe.band == band) & (fe.station == st) & (fe.rx_region == rg)]
    return r.iloc[0] if len(r) else None


def FK(st, rg):
    r = fk[(fk.station == st) & (fk.rx_region == rg)]
    return r.iloc[0] if len(r) else None


def P(pair, band, rg=None):
    d = pr[(pr.pair == pair) & (pr.band == band) & (pr.region == rg)] if rg else ps[(ps.pair == pair) & (ps.band == band)]
    return d.iloc[0] if len(d) else None


def db(x):
    return f"{x:+.1f} dB"


r15 = reach[reach.band == "15m"]
sp15 = r15.pivot(index="hour", columns="call", values="spots")
eu15 = r15.pivot(index="hour", columns="call", values="eu_skimmers")
H = pd.Timestamp("2026-11-28 15:00")
n_raw, n_kept = int(scr.raw.sum()), int(scr.kept.sum())
ts = pd.read_csv(OUT / "target_spots.csv")
n_sk = ts.skimmer.nunique()
eukm = ts[(ts.region == 'EU') & (ts.band == '15m')].groupby('call').km.median()
k1e = ts[(ts.call == 'K1DG') & (ts.region == 'NA-E')].km
longest = sil.loc[sil[sil.call == "N2IC"].minutes.idxmax()]

# ================= title =================
para("CQ World Wide DX Contest · CW · 28–29 November 2026", size=10, color=GREY, after=2)
p = doc.add_paragraph(); r = p.add_run("Heard From the Desert"); r.bold = True; r.font.size = Pt(24); r.font.color.rgb = NAVY
p.paragraph_format.space_after = Pt(0)
para("What the Reverse Beacon Network shows about N2IC, ND7K and K6LL in the Southwest, with K1DG in New England for comparison",
     size=13, color=GREY, after=4)
para(f"Contest period 0000Z 28 November to 2359Z 29 November 2026 · RBN data only (no logs) · {n_kept:,} validated spots · Analysis dated 4 December 2026",
     size=9, color=GREY, after=12)

# ================= short version =================
doc.add_heading("The short version", level=1)
para(f"Three big Southwest stations and one big Northeast station, 48 hours, and {n_kept:,} automatic signal reports from {n_sk} skimmers worldwide. "
     "The method is the one used for the 2026 NYQP mobile study: compare stations only where the same skimmer heard them at nearly the same time, "
     "so differences in skimmers, propagation and time of day cancel out. No logs were used, so this shows how loud each station was and when it was "
     "calling CQ, not how many contacts it made.")
k6 = {rg: F("15m", "K6LL", rg) for rg in ["all", "EU", "JA", "SA", "NA-E", "NA-W"]}
bullet(f" On 15 m, K6LL was heard {abs(k6['EU'].db):.1f} dB louder than N2IC at European skimmers, {db(k6['JA'].db)} in Japan and {db(k6['SA'].db)} in South America, "
       f"and about 2 dB louder than ND7K at the same skimmers in Europe, Japan, the rest of Asia and Africa (direct-pair medians of +2 dB in each of those regions). Its spots were also the furthest above the skimmers' decode floor: only {floor.loc['K6LL', '15m']:.0f}% were within 3 dB of it, "
       f"against {floor.loc['ND7K', '15m']:.0f}–{floor.loc['K1DG', '15m']:.0f}% for the others.", bold_lead="K6LL, operating remotely at KW7MM, had the loudest 15 m signal in the Southwest.")
bullet(f" At European skimmers K1DG was {abs(-FK('K6LL', 'EU').db):.1f} dB louder than K6LL and {abs(F('15m', 'K1DG', 'EU').db):.1f} dB louder than N2IC, which is what a path about 3,000 km shorter "
       f"(one or two fewer hops) should give. In the hours both were calling CQ on 15 m, K1DG was heard by more European skimmers on Sunday, but on Saturday from 1400 to 1600Z "
       f"K6LL was heard by more ({int(eu15.loc[H, 'K6LL'])} against {int(eu15.loc[H, 'K1DG'])} in the 1500Z hour). To South America the two were even "
       f"({db(FK('K6LL', 'SA').db)} for K6LL); to North America K6LL was far louder, mostly because many NA skimmers are inside K1DG's skip zone.",
       bold_lead="K1DG had the geographic edge into Europe, as expected, and used it.")
f40 = {rg: F("40m", "ND7K", rg) for rg in ["all", "EU", "JA", "SA", "NA-E", "NA-W"]}
bullet(f" Pooled over all skimmers ND7K was {abs(f40['all'].db):.1f} dB louder than N2IC on 40 m, but the advantage was all toward eastern North America ({db(f40['NA-E'].db)}). "
       f"At European, Japanese and South American skimmers N2IC was louder by 1–2 dB (ND7K {db(f40['EU'].db)}, {db(f40['JA'].db)}, {db(f40['SA'].db)}). "
       f"On 20 m N2IC led everywhere ({db(F('20m', 'ND7K').db)} for ND7K overall) and on 10 m by {abs(F('10m', 'ND7K').db):.1f} dB; 15 m was even ({db(F('15m', 'ND7K').db)}).",
       bold_lead="ND7K versus N2IC: different strengths by band and direction.")
bullet(f" During the Saturday 15 m opening to Europe, in the 1500Z hour ND7K was spotted {int(sp15.loc[H, 'ND7K'])} times on 15 m but by only {int(eu15.loc[H, 'ND7K'])} "
       f"European skimmers, against {int(eu15.loc[H, 'N2IC'])} for N2IC and {int(eu15.loc[H, 'K6LL'])} for K6LL in the same hour. Over the contest only "
       f"{int(summ[(summ.call == 'ND7K') & (summ.band == '15m')].eu_skimmers.iloc[0])} European skimmers ever heard ND7K on 15 m (N2IC 72, K6LL 79). Where a European skimmer "
       "did hear both, ND7K was within a dB of N2IC, so this looks like where the antenna was pointed, or how it performs at the low angles Europe needs, rather than raw signal. "
       "The ND7K team will know which.", bold_lead="ND7K's 15 m signal largely missed Europe.")
bullet(f" ND7K was spotted in {act.loc['ND7K', 'total_active_h']:.1f} of the 48 hours, almost always on one band at a time, as a multi-single run station should be. "
       f"N2IC was spotted in {act.loc['N2IC', 'total_active_h']:.1f} hours and alternated CQs between two bands much of the time "
       f"({pat.loc['N2IC', 'pct_spots_other_band_within_2min']:.0f}% of its spots had a spot on another band within two minutes): the signature of SO2R. "
       f"N2IC had {pat.loc['N2IC', 'silent_h']:.1f} hours with no spots at all, the longest {longest.minutes / 60:.1f} hours from {longest.start:%H%M}Z on Sunday "
       "(off time or search-and-pounce; the RBN cannot tell which).", bold_lead="Time on the air: ND7K never stopped; N2IC ran two radios.")
bullet(f" Both 15 m single-banders were spotted only on 15 m. K6LL called CQ in {act.loc['K6LL', 'total_active_h']:.1f} hours and K1DG in {act.loc['K1DG', 'total_active_h']:.1f}. "
       f"K6LL sent noticeably slower CW (median {tot.loc['K6LL', 'median_wpm']:.0f} wpm against 32–33 for the others), ran low in the band (21015 and 21032 kHz were its busiest "
       f"frequencies; K1DG's were 21080 and 21057), and kept calling CQ until about 0115Z, long after Europe closed.", bold_lead="The single-banders.")
bullet(f" Planetary Kp reached {kp.kp.max():.1f} at 1800–2100Z on Saturday (daily Ap {int(kp.daily_ap.iloc[0])} then {int(kp.daily_ap.iloc[-1])}); solar flux was about 101. "
       "Despite that, 15 m and 20 m both opened well to Europe on both days: at the peaks, more than 700 different North American calls an hour were spotted calling CQ by European skimmers on 15 m.",
       bold_lead="Conditions: unsettled Saturday, quieter Sunday, high bands open.")

# ================= 1. stations =================
h = doc.add_heading("1. The stations", level=1)
table([
    ["N2IC", "New Mexico", "Single operator, all band", "Not an RBN node; position approximate (state level)"],
    ["ND7K", "Arizona (DM34)", "Multi-operator, single transmitter", "Grid of the ND7K RBN node, DM34OB"],
    ["K6LL", "Arizona (DM42), KW7MM station, remote", "Single operator; single-band 15 m (inferred)", "Grid of the KW7MM RBN node, DM42MM"],
    ["K1DG", "New Hampshire", "Single operator; single-band 15 m (inferred)", "Not an RBN node; position approximate (state level)"],
], ["Call", "Location", "Category", "Position used for distances"], [0.6, 1.9, 2.0, 2.0], size=8.5, first_col_bold=True)
para("The study set out to compare KW7MM, ND7K and N2IC, three large stations in the Southwest, with K1DG in New Hampshire as an East Coast reference. "
     "KW7MM never appears as a transmitting call in the RBN files. Messages to K2UA say K6LL operated the KW7MM station remotely under his own call, and the RBN "
     "supports that: KW7MM's own three skimmers (KW7MM, KW7MM-3 and KW7MM-4, all on 15 m during the contest) reported K1DG, N2IC and ND7K "
     f"{int(kw.spots.sum())} times between them but never once reported K6LL. A skimmer at the same site as a 1500 W transmitter would be expected to be blanked or "
     "overloaded while that transmitter is on the air. K6LL is therefore treated here as a station in southern Arizona.")
para("Categories for N2IC (single operator) and ND7K (multi-single) are as supplied by K2UA. K6LL and K1DG were spotted on 15 m and nothing else "
     "(99.9% of raw spots; the rest were isolated misreads), so both are treated as single-band 15 m entries. Assisted status is not known and does not matter for this analysis. "
     "All four stations are assumed to have run about 1500 W, so no power correction is made: every dB difference here is antenna, location, and terrain together.")

# ================= 2. method =================
doc.add_heading("2. How the RBN sees a contest station", level=1)
para("Each RBN skimmer decodes CW across its band and reports every station it hears calling CQ, with a signal-to-noise ratio (SNR) in dB. "
     "A station is spotted only while it is calling CQ; search-and-pounce contacts and listening are invisible. So spots measure transmitted signal and CQ time, "
     "and nothing about receive performance or contact totals.")
para("SNR depends far more on the skimmer, its antenna, its noise and its distance than on the transmitting station. Two tools remove that:")
bullet(" For each band, every spot's SNR is modelled as a station effect plus a skimmer effect plus a 2-hour time-block effect, fitted by least squares over skimmers that heard at "
       "least two of the stations. The station effects, relative to N2IC, are the comparison. The same model is fitted separately for European, eastern and western North American, Japanese and South American skimmers.",
       bold_lead="Matched model.")
bullet(" Each spot of one station is paired with the nearest spot of another station by the same skimmer, on the same band, within ±10 minutes; the median difference is reported.",
       bold_lead="Direct pairs.")
bullet(" For each skimmer, its decode floor is the 2nd percentile of everything it reported on that band during the contest. A station often within 3 dB of the floor was "
       "frequently barely decodable, so its weaker moments went unreported and its average SNR is flattered.", bold_lead="Decode floor.")
doc.add_heading("2.1 Screening the spots without logs", level=2)
para(f"The NYQP study checked every spot against the stations' logs. Without logs here, a spot is kept only if it is on a contest band, on 15 m for the two single-band "
     f"entries, and corroborated by a second skimmer that heard the same call on the same band within ±1 kHz and ±10 minutes. Isolated single-skimmer spots are where misreads "
     f"of other calls concentrate. Of {n_raw:,} raw spots, {n_raw - n_kept} ({(n_raw - n_kept) / n_raw:.1%}) were removed. Portable variants seen in the data "
     "(N2IC/1, N2IC/4, ND7K/7, ND7K/M; 72 spots in all) are probably misreads and were not merged in.")
rows = []
for c in CALLS:
    d = scr[scr.call == c]
    rows.append([c, f"{int(d.raw.sum()):,}", f"{int(d.kept.sum()):,}", f"{int(d.dropped.sum())}", f"{100 * d.dropped.sum() / d.raw.sum():.1f}%"])
table(rows, ["Station", "Raw spots", "Kept", "Removed", "Share removed"], [1.0, 1.2, 1.2, 1.2, 1.2], size=9, first_col_bold=True)

# ================= 3. conditions =================
doc.add_heading("3. Radio conditions", level=1)
figure("f7_conditions.png", "Top: planetary Kp. Bottom: how many different North American stations calling CQ were heard by European skimmers each hour, by band. "
       "Band lines use colours not used for the stations.")
para(f"Saturday was unsettled: Kp {kp.kp.iloc[0]:.1f} at the start and {kp.kp.max():.1f} at 1800–2100Z, daily Ap {int(kp.daily_ap.iloc[0])}. Sunday was quieter "
     f"(Ap {int(kp.daily_ap.iloc[-1])}, Kp 1.3–3.7). Solar flux was {kp.f107_obs.iloc[0]:.0f}–{kp.f107_obs.iloc[-1]:.0f} and the sunspot number 44–46. "
     "From North America to Europe, 15 m peaked at about 1500Z on both days, 20 m at about 1700–1800Z, 10 m briefly around 1500Z, and 40 m ran overnight. "
     "The Sunday peaks on 15 m and 20 m were as high as Saturday's, so the disturbance cost little on the high bands. For the Southwest stations the "
     "European window on 15 m was short: roughly 1400 to 1700Z.")

# ================= 4. time =================
doc.add_heading("4. When and where each station called CQ", level=1)
figure("f1_timeline.png", "Every validated spot by band and time. Gaps are times with no CQ heard: off time, or search-and-pounce.", width=6.5)
figure("f2_active_hours.png", "Hours containing at least one spot, by band (5-minute bins). A station alternating CQs on two bands counts on both.")
rows = []
for c in CALLS:
    rows.append([c, f"{int(tot.loc[c, 'spots']):,}", f"{int(tot.loc[c, 'skimmers'])}", f"{int(tot.loc[c, 'eu_skimmers'])}",
                 f"{act.loc[c, 'total_active_h']:.1f}", f"{pat.loc[c, 'silent_h']:.1f}", f"{pat.loc[c, 'pct_spots_other_band_within_2min']:.0f}%",
                 f"{int(pat.loc[c, 'band_changes'])}", f"{tot.loc[c, 'median_wpm']:.0f}"])
table(rows, ["Station", "Spots", "Skimmers", "EU skimmers", "Hours with spots", "Hours silent", "Other band ≤2 min", "Band changes", "WPM"],
      [0.6, 0.65, 0.7, 0.75, 0.75, 0.7, 0.85, 0.7, 0.5], size=8.5, first_col_bold=True)
para("“Hours silent” counts gaps of more than 30 minutes with no spot on any band. “Other band ≤2 min” is the share of spots with a spot on a different band within two minutes, "
     "the SO2R measure used for N2T in the NYQP study. Band changes count minute-to-minute changes of the busiest band.", size=9, italic=True, color=GREY)
doc.add_heading("4.1 N2IC: two radios, two bands", level=2)
para(f"N2IC's pattern is SO2R throughout: long stretches with CQs alternating between two bands, for example 40 and 80 m overnight, 20 and 15 m on Saturday morning, "
     f"and 15 and 10 m on Saturday afternoon. {pat.loc['N2IC', 'pct_spotted_minutes_on_2plus_bands']:.0f}% of the minutes in which N2IC was spotted had spots on two bands. "
     f"N2IC was spotted in {act.loc['N2IC', 'total_active_h']:.1f} hours. Its silent periods total {pat.loc['N2IC', 'silent_h']:.1f} hours, the longest "
     f"{longest.start:%H%M}–{longest.end:%H%M}Z on Sunday morning, which looks like an off period. The remaining short gaps are probably search-and-pounce.")
doc.add_heading("4.2 ND7K: one run signal, all weekend", level=2)
two_m = two.m.nunique()
para(f"ND7K was spotted in {act.loc['ND7K', 'total_active_h']:.1f} of 48 hours; its only silence over 30 minutes was 42 minutes, 1126–1208Z on Saturday. "
     f"As a multi-single, ND7K's multiplier station may not call CQ, so its RBN spots should all come from the run signal, and they almost always sit on one band at a time: "
     f"only {pat.loc['ND7K', 'pct_spotted_minutes_on_2plus_bands']:.1f}% of spotted minutes show two bands. ND7K spent its nights on 40 m (it was spotted on 40 m "
     f"{act.loc['ND7K', '40m'] / 60:.0f} hours, against N2IC's {act.loc['N2IC', '40m'] / 60:.0f}) and spent time on 80 m mainly on Sunday between 0500 and 0800Z.")
para(f"In {two_m} minutes ND7K was spotted by two or more skimmers on each of two bands. Most fall at band changes, with the old band's spots tailing off as the new band starts "
     "(1506Z Saturday, 20 to 15 m). A few are single-minute bursts on a second band while the run carried on, for example 26 skimmers on 3549.2 kHz at 0650Z and 12 on "
     "1835.0 kHz at 0844Z on Saturday while the 40 m run continued on 7069.1 kHz. Between 1417 and 1445Z on Sunday, spots alternate between 40 m (7008.9 kHz) and 20 m (14105.0 kHz). "
     "The RBN cannot say which transmitter produced these or what was sent, and a skimmer's CQ tag does not prove a CQ. ND7K's log, which must show which signal made each contact, "
     "would settle it. They are listed in the workbook (ND7K_Two_Band_Minutes) for completeness.")
doc.add_heading("4.3 K6LL and K1DG: 15 m from opening to close", level=2)
para(f"K1DG came on with the 15 m opening at about 1100Z both days and was spotted until about 2300Z Saturday and 2200Z Sunday. K6LL's 15 m opens later from Arizona; "
     f"it was spotted from about 1330Z and kept calling into the evening, until about 0115Z, long after Europe had closed. "
     f"K6LL was spotted on 15 m in {act.loc['K6LL', '15m'] / 60:.1f} hours and K1DG in {act.loc['K1DG', '15m'] / 60:.1f}. "
     f"K6LL used {int(pat.loc['K6LL', 'distinct_run_freqs'])} different (1 kHz) run frequencies and K1DG {int(pat.loc['K1DG', 'distinct_run_freqs'])}.")

# ================= 5. signals =================
doc.add_heading("5. Signal strength, matched skimmer by skimmer", level=1)
figure("f5_fixed_effects.png", "Each station's signal relative to N2IC, from the matched model (same skimmer, same 2-hour block), all receivers pooled. 160 m is omitted (ND7K had 11 usable spots).")
para("Pooled results mix directions, and for stations 3,000 km apart they mix very different paths. Splitting by where the skimmer is gives the clearer picture:")
figure("f6_15m_by_region.png", "15 m, by receive region. EU = Europe; NA-E and NA-W = North American skimmers east and west of 100°W; JA = Japan; SA = South America. K1DG had too few Japanese spots to include.")
rows = []
for band in ["80m", "40m", "20m", "15m", "10m"]:
    for st in ["ND7K", "K6LL", "K1DG"]:
        cells = []
        for rg in ["all", "EU", "JA", "SA", "NA-E", "NA-W"]:
            r = F(band, st, rg)
            cells.append(f"{r.db:+.1f} ± {1.96 * r.se_db:.1f}" if r is not None else "–")
        if cells[0] != "–":
            rows.append([band, st] + cells)
table(rows, ["Band", "Station", "All", "EU", "JA", "SA", "NA-E", "NA-W"], [0.5, 0.6, 0.95, 0.95, 0.95, 0.95, 0.95, 0.95], size=8)
para("dB relative to N2IC, with 95% intervals. A dash means too few spots (fewer than 30 for either station) at skimmers in that region.", size=9, italic=True, color=GREY)

doc.add_heading("5.1 15 meters: four stations on one band", level=2)
para(f"15 m is the one band all four stations share, and the one where the comparison is richest. Among the Southwest stations, K6LL was the loudest toward every DX region: "
     f"{db(k6['EU'].db)} over N2IC in Europe, {db(k6['JA'].db)} in Japan, {db(k6['SA'].db)} in South America. Against ND7K the direct pairs give a remarkably steady "
     f"+2 dB to K6LL in Europe, Japan, the rest of Asia and Africa, and 4–5 dB in North America (the median of all {int(P('K6LL vs ND7K', '15m').pairs):,} pairs at {int(P('K6LL vs ND7K', '15m').skimmers)} skimmers is "
     f"{P('K6LL vs ND7K', '15m').median_db:+.0f} dB, pulled up by the many North American pairs). That steadiness across directions suggests antenna gain rather than heading. "
     f"ND7K and N2IC were even on 15 m ({db(F('15m', 'ND7K').db)} pooled, {db(F('15m', 'ND7K', 'EU').db)} in Europe, {db(F('15m', 'ND7K', 'JA').db)} in Japan).")
para(f"Toward North America, K6LL's margin over N2IC was larger ({db(k6['NA-E'].db)} east, {db(k6['NA-W'].db)} west of 100°W). Many North American skimmers are "
     "close enough that skip distance and take-off angle dominate, so the DX regions are the fairer test of the antennas.")
doc.add_heading("5.2 K6LL and K1DG: the single-band head-to-head", level=2)
figure("f9_15m_paired_hourly.png", "15 m, K6LL minus each other station at the same skimmer within 10 minutes, median per hour. Positive means K6LL was louder.")
para(f"Against K1DG the answer depends entirely on where the skimmer is. In Europe K1DG was {abs(-FK('K6LL', 'EU').db):.1f} dB louder (matched model; the direct pairs give a median of "
     f"{-P('K6LL vs K1DG', '15m', 'EU').median_db:+.0f} dB). The median European skimmer that heard K1DG on 15 m was {eukm['K1DG']:,.0f} km away; for K6LL it was "
     f"{eukm['K6LL']:,.0f} km, one or two extra ionospheric hops, so a 3–5 dB European deficit for any Southwest station is normal. The relevant comparison for K6LL is with N2IC and ND7K, "
     f"which faced the same path and trailed K1DG in Europe by more ({db(-FK('ND7K', 'EU').db)} for K1DG over ND7K and {db(F('15m', 'K1DG', 'EU').db)} over N2IC).")
para(f"To South America K6LL and K1DG were even ({db(FK('K6LL', 'SA').db)} for K6LL). To North America K6LL was far louder ({db(FK('K6LL', 'NA-E').db)} at eastern skimmers), "
     f"but {100 * (k1e < 1500).mean():.0f}% of K1DG's eastern North American spots came from skimmers within 1,500 km of it (median {k1e.median():,.0f} km), inside or near the 15 m skip zone, "
     "where K1DG is heard weakly or by ground wave. That number says more about geography than about antennas. The hourly view shows the same thing: on Sunday "
     "K6LL's margin swings from about −5 dB during the European opening (when most pairs are European skimmers) to +10 to +12 dB in the afternoon (when most pairs are "
     "North American); on Saturday afternoon it reached +20 dB.")
pairs_tbl = []
for rg in ["EU", "SA", "AF", "OC", "NA-E", "NA-W"]:
    r = P("K6LL vs K1DG", "15m", rg)
    if r is not None:
        pairs_tbl.append([rg, f"{int(r.pairs):,}", f"{int(r.skimmers)}", f"{r.median_db:+.0f} dB"])
table(pairs_tbl, ["Skimmer region", "Pairs", "Skimmers", "Median K6LL − K1DG"], [1.4, 1.0, 1.0, 1.6], size=9, first_col_bold=True)

doc.add_heading("5.3 ND7K and N2IC on the other bands", level=2)
para(f"40 m carried more of ND7K's spots than any other band ({int(summ[(summ.call == 'ND7K') & (summ.band == '40m')].spots.iloc[0]):,}). Pooled, ND7K was {abs(f40['all'].db):.1f} dB louder than N2IC, "
     f"but the regional split shows that comes from eastern North American skimmers ({db(f40['NA-E'].db)}), which supply more than half of the 40 m data. "
     f"To Europe ({db(f40['EU'].db)}), Japan ({db(f40['JA'].db)}), South America ({db(f40['SA'].db)}) and western North America ({db(f40['NA-W'].db)}), N2IC was slightly ahead. "
     "That pattern, strong to the east at medium distance and a little weaker at long range, is what a higher-angle pattern or a heading favouring the eastern US would produce.")
para(f"On 20 m N2IC was louder in every region ({db(F('20m', 'ND7K', 'EU').db)} for ND7K in Europe, {db(F('20m', 'ND7K', 'NA-E').db)} eastern NA, {db(F('20m', 'ND7K', 'JA').db)} Japan). "
     f"On 10 m N2IC led by {abs(F('10m', 'ND7K').db):.1f} dB pooled, mainly at eastern NA skimmers. On 80 m ND7K was {abs(F('80m', 'ND7K').db):.1f} dB louder, almost entirely at "
     "North American skimmers. 160 m has too little data (ND7K made only a few minutes of CQs there).")
doc.add_heading("5.4 How often each station was near the decode floor", level=2)
rows = [[c] + [("–" if pd.isna(floor.loc[c, b]) else f"{floor.loc[c, b]:.0f}%") for b in BANDS] for c in CALLS]
table(rows, ["Station"] + BANDS, [0.8] + [0.8] * 6, size=9, first_col_bold=True)
para(f"Share of spots within 3 dB of the skimmer's decode floor. K6LL's {floor.loc['K6LL', '15m']:.0f}% on 15 m is the lowest of any station on any band. ND7K's "
     f"{floor.loc['ND7K', '10m']:.0f}% on 10 m is the highest: much of ND7K's 10 m signal was marginal, consistent with its 10 m deficit to N2IC.")

# ================= 6. reach =================
doc.add_heading("6. Reach: who heard whom", level=1)
figure("f3_hourly_skimmers.png", "Distinct skimmers per hour, all bands. Dips are band changes, search-and-pounce, or off time.")
figure("f4_15m_eu.png", "15 m to Europe, 1000Z Saturday to 2000Z Sunday. Top: distinct European skimmers per hour. Bottom: as a share of all European skimmers reporting on 15 m that hour.")
para(f"Reach counts skimmers, so it depends on CQ time and the band chosen as much as on signal. On Saturday morning K6LL reached more of Europe than anyone in the "
     f"1400Z and 1500Z hours ({int(eu15.loc[H, 'K6LL'])} European skimmers at 1500Z, "
     f"against {int(eu15.loc[H, 'K1DG'])} for K1DG and {int(eu15.loc[H, 'N2IC'])} for N2IC), while K1DG may have been searching and pouncing for part of those hours: "
     f"K1DG's spot count fell from {int(sp15.loc['2026-11-28 13:00', 'K1DG'])} at 1300Z to {int(sp15.loc['2026-11-28 14:00', 'K1DG'])} at 1400Z. "
     "On Sunday the order reversed: K1DG reached 74 European skimmers in the 1500Z hour, the most of any station in any hour, and N2IC was briefly ahead of K6LL at 1400Z.")
para("ND7K's 15 m European reach stands apart: in the hours it was on 15 m during the Saturday opening it reached 10–13 European skimmers, against "
     "30–67 for K6LL and 37 for N2IC in the same hours. Its 20 m European reach (44 skimmers over the contest, against N2IC's 84) shows a similar, smaller gap.")
figure("f8_reach_distance.png", "Distinct skimmers over the whole contest by distance from the station. Distances from the approximate N2IC and K1DG positions are good to a few hundred km.")
rr = reg.set_index(["call", "band"])
rows = []
for c, b in [("N2IC", "40m"), ("ND7K", "40m"), ("N2IC", "20m"), ("ND7K", "20m"), ("N2IC", "15m"), ("ND7K", "15m"), ("K6LL", "15m"), ("K1DG", "15m")]:
    v = rr.loc[(c, b)]
    rows.append([c, b] + [str(int(v[k])) for k in ["EU", "NA-E", "NA-W", "JA", "AS", "SA", "OC", "AF"]])
table(rows, ["Station", "Band", "EU", "NA-E", "NA-W", "JA", "Asia", "SA", "OC", "AF"], [0.6, 0.5] + [0.6] * 8, size=8.5, first_col_bold=True)
para("Distinct skimmers over the whole contest, by region.", size=9, italic=True, color=GREY)

# ================= 7. takeaways =================
doc.add_heading("7. What each station can take away", level=1)
doc.add_heading("K6LL (at KW7MM)", level=3)
bullet(" The KW7MM 15 m antennas gave the strongest Southwest 15 m signal: 1–2 dB ahead to Europe and Japan, more to South and North America, with the fewest marginal spots of any station on any band.")
bullet(" The European window from Arizona is short (about 1400–1700Z). Saturday's was used well; on Sunday K6LL reached fewer European skimmers than K1DG at 1400Z and 1500Z, and fewer than N2IC at 1400Z.")
bullet(" K6LL kept calling CQ on 15 m until about 0115Z, hours after K1DG's last spots: an evening window that an East Coast single-bander does not get.")
doc.add_heading("K1DG", level=3)
bullet(" In Europe K1DG out-signalled every Southwest station by 3.5–4.6 dB and reached the most European skimmers in any single hour (74, Sunday 1500Z).")
bullet(" To South America K1DG and K6LL were even. The large North American deficit is skip-zone geometry, not antenna performance.")
doc.add_heading("N2IC", level=3)
bullet(" N2IC ran SO2R for much of the weekend, was louder than ND7K on 20 m and 10 m, and was slightly ahead of ND7K at long range on 40 m.")
bullet(f" It was spotted in {act.loc['N2IC', 'total_active_h']:.0f} hours against ND7K's {act.loc['ND7K', 'total_active_h']:.0f}: a single operator's off time and search-and-pounce show up directly as fewer CQ hours.")
doc.add_heading("ND7K", level=3)
bullet(" ND7K's 40 m signal led N2IC toward eastern North America by about 5 dB, and its overnight 40 m run was the longest of the group.")
bullet(" Its 15 m signal reached remarkably few European skimmers during the openings, and its 20 m and 10 m signals trailed N2IC's. The 15 m beam heading during the European "
       "opening, and the 10 m antenna, are the first places to look.")

# ================= 8. caveats =================
doc.add_heading("8. Caveats and confidence", level=1)
bullet(" Without logs, spots were screened by corroboration only. Misreads of other calls that two skimmers made alike, and real spots heard by only one skimmer, are "
       "both possible; at under 2% of spots either way, they do not move the matched results.", bold_lead="No logs.")
bullet(" The comparison assumes all four stations ran about 1500 W. If any ran less on some band, that band's difference includes the power gap.", bold_lead="Power.")
bullet(" K1DG and K6LL are treated as single-band 15 m entries because the RBN shows nothing else; K6LL's location rests on reports that he operated KW7MM remotely, "
       "supported by the KW7MM skimmers never reporting him.", bold_lead="Categories and location.")
bullet(" N2IC and K1DG positions are state-level approximations. They affect only the distance bins in the reach-by-distance figure, not the matched model or the pairs.",
       bold_lead="Positions.")
bullet(" Matched results reflect the skimmers that heard both stations. A station that a region's skimmers mostly did not hear (ND7K on 15 m in Europe) is compared only "
       "on the few spots that did get through, so reach and SNR must be read together.", bold_lead="Selection.")
bullet(" Close-in skimmers, especially in the skip zone, measure geometry more than antennas. The DX regions (EU, JA, SA) are the cleanest test.", bold_lead="Geometry.")
bullet(" RBN spot rates are not QSO rates. A station with a big pileup may CQ less often and draw fewer spots per hour.", bold_lead="Spots are not QSOs.")

# ================= appendix =================
doc.add_heading("Appendix A. Spot summary by station and band", level=1)
rows = []
for _, r in summ.iterrows():
    rows.append([r.call, r.band, f"{int(r.spots):,}", int(r.skimmers), int(r.eu_skimmers), int(r.ja_as_skimmers), f"{r.median_snr:.0f}", f"{r.max_km:,.0f}", f"{r.median_wpm:.0f}"])
table(rows, ["Station", "Band", "Spots", "Skimmers", "EU", "JA/Asia", "Median SNR", "Max km", "WPM"], [0.6, 0.5, 0.65, 0.7, 0.5, 0.65, 0.8, 0.8, 0.5], size=8)
doc.add_heading("Appendix B. Method details", level=1)
bullet(f" RBN raw daily files for 28 and 29 November 2026 (reversebeacon.net): CW spots of N2IC, ND7K, K6LL and K1DG from 0000Z 28 Nov to 2359Z 29 Nov, {n_raw:,} raw and {n_kept:,} after screening. "
       "Skimmer locations come from the RBN node list (Maidenhead grid), fetched 4 December 2026; about 95% of spots are from skimmers with a known grid. "
       "Regions are by skimmer continent, with North America split at 100°W and Japan separated from the rest of Asia.", bold_lead="Data.")
bullet(" A spot is kept if it is on 160–10 m (WARC excluded), on 15 m for K6LL and K1DG, and confirmed by another skimmer that reported the same call on the same band within ±1 kHz and ±10 minutes.",
       bold_lead="Screening.")
bullet(" For each band (and each receive region), SNR = station effect + skimmer effect + 2-hour block effect, fitted by least squares on skimmers that heard at least two of the stations; "
       "N2IC = 0 (and K1DG = 0 for the 15 m head-to-head). Regional fits require at least 30 spots from each station compared. Intervals are ±1.96 standard errors.",
       bold_lead="Matched model.")
bullet(" Nearest spot of station B by the same skimmer, same band, within ±10 minutes of each spot of station A (NYQP used ±15 minutes; CQWW activity is dense enough for 10). Summaries need at least 10 pairs.",
       bold_lead="Direct pairs.")
bullet(" Hours with spots count 5-minute bins with at least one spot. Silences are gaps of more than 30 minutes with no spot on any band. Band segments are built per band, ending at a gap of more than 15 minutes.",
       bold_lead="Time measures.")
bullet(" Geomagnetic Kp/ap, Ap, sunspot number and F10.7: GFZ Helmholtz Centre for Geosciences (Kp_ap_Ap_SN_F107_nowcast). Contest period and category rules: cqww.com/rules.htm (2026 rules).",
       bold_lead="Conditions and rules.")
bullet(" All tables are in CQWW2026_CW_RBN_Comparison_Tables.xlsx; scripts are in the project's scripts folder, and run_all.sh rebuilds everything from the raw RBN files.",
       bold_lead="Reproducibility.")

for s in doc.sections:
    fp = s.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("CQWW CW 2026 · RBN comparison: N2IC, ND7K, K6LL, K1DG · page "); r.font.size = Pt(8); r.font.color.rgb = GREY
    for code in ("begin", None, "end"):
        if code is None:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = "PAGE"
            rr = fp.add_run(); rr.font.size = Pt(8); rr._r.append(it)
        else:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), code)
            rr = fp.add_run(); rr.font.size = Pt(8); rr._r.append(fc)

doc.save(DOC)
print("wrote", DOC, "figures:", FIGNO[0])
