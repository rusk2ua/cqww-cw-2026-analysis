# CQWW CW 2026 RBN Analysis

How the Reverse Beacon Network (RBN) heard four big stations in the 2026 CQ World Wide DX Contest, CW (28–29 November 2026):

| Call | Location | Category |
|---|---|---|
| N2IC | New Mexico | Single operator, all band |
| ND7K | Arizona | Multi-operator, single transmitter |
| K6LL | Arizona, operated remotely at the KW7MM station | Single operator, 15 m (inferred from the RBN) |
| K1DG | New Hampshire | Single operator, 15 m (inferred from the RBN) |

The method follows the 2026 NYQP mobile study: stations are compared only where the same skimmer heard them at nearly the same time, so the skimmer's antenna, noise and distance cancel out. No logs were used, so this measures transmitted signal and time spent calling CQ, not contacts or receive performance.

**Version:** 2026.12.04

## What's here

- `report/CQWW2026_CW_RBN_Comparison.pdf` and `.docx`: the 12-page report with figures
- `report/CQWW2026_CW_RBN_Comparison_Tables.xlsx`: every table (29 sheets, README sheet first)
- `report/figures/`: the report's charts as PNG
- `scripts/`: the analysis pipeline, in run order
- `web/`: the interactive web page (`index.html`) and its datasets (`data/*.json`)
- `docs/`: the same page as a standalone site, published with GitHub Pages at https://rusk2ua.github.io/cqww-cw-2026-analysis/
- `work/out/`: intermediate tables (CSV and parquet) written by `03_analysis.py`
- `work/ext/`: reference downloads: the RBN node list (`skt.html`) and the GFZ Kp nowcast (`kp.txt`)

## Main findings

- On 15 m, K6LL was the strongest Southwest signal: +1.1 dB over N2IC at European skimmers, +1.0 dB in Japan, +6.3 dB in South America, and about 2 dB over ND7K in every DX region.
- K1DG was 3.5 dB louder than K6LL in Europe (a shorter path, one or two fewer hops); the two were even into South America.
- ND7K's 40 m lead over N2IC (+2.2 dB overall) came entirely from eastern North America (+5.4 dB); N2IC was slightly louder in Europe, Japan and South America, and louder on 20 m and 10 m.
- ND7K's 15 m signal reached few European skimmers during the openings, though it was level with N2IC where both were heard.

See the report for the full analysis and caveats.

## Running it

The raw RBN files are not in this repo (about 1.2 GB). Download the daily files for 28 and 29 November 2026 from the RBN raw data download page on https://www.reversebeacon.net/ and unzip them into `raw-rbn-data/` as `20261128.csv` and `20261129.csv`. Then:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
PY=.venv/bin/python ./run_all.sh
```

The PDF step needs LibreOffice (`soffice`) on the path.

## What has and hasn't been checked

- Checked: the pipeline runs end to end on the 28–29 Nov 2026 RBN files; the figures and report pages were inspected after rendering; the web page's own check passed in the Claude artifact viewer.
- Spot screening uses a second-skimmer corroboration rule, not the stations' logs. Under 2% of spots were removed.
- Not verified: output power (all stations assumed 1500 W), the K6LL/K1DG single-band categories, and K6LL's location (from reports that he operated KW7MM remotely, supported by KW7MM's own skimmers never reporting K6LL). N2IC and K1DG positions are state-level approximations and affect only the distance bins.
- The ND7K two-band minutes (workbook sheet `ND7K_Two_Band_Minutes`) are RBN observations only; the RBN cannot say which transmitter sent them. ND7K's log would settle it.

## Sources

- Reverse Beacon Network raw data and node list: https://www.reversebeacon.net/
- Contest period and category rules: https://www.cqww.com/rules.htm (2026 rules)
- Kp, ap, F10.7 and sunspot number: GFZ Helmholtz Centre for Geosciences, Kp_ap_Ap_SN_F107_nowcast (CC BY 4.0; sunspot numbers CC BY-NC 4.0, WDC-SILSO)

## License

MIT. See `LICENSE`.
