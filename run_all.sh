#!/bin/sh
# Rebuild everything from the raw RBN CSVs. Run from the project folder.
# Needs Python 3 with the packages in requirements.txt (set PY to use a venv), and LibreOffice (soffice) for the PDF.
# Downloads used (already in work/ext): RBN node list (skt.html) and GFZ Kp nowcast (kp.txt).
set -e
PY="${PY:-python3}"
$PY -I scripts/01_prep.py        # RBN CSVs -> CW spots in the contest window (parquet)
$PY -I scripts/02_skimmers.py    # RBN node list -> skimmer grid/lat/lon
$PY -I scripts/03_analysis.py    # screening, matched model, pairs, reach, conditions
$PY -I scripts/05_figures.py     # report/figures/*.png
$PY -I scripts/06_workbook.py    # report/CQWW2026_CW_RBN_Comparison_Tables.xlsx
$PY -I scripts/07_report.py      # report/CQWW2026_CW_RBN_Comparison.docx
$PY -I scripts/08_web_data.py    # web/data/*.json (datasets attached to the web page)
$PY -I scripts/09_pages.py       # docs/ standalone site for GitHub Pages
(cd report && soffice --headless --convert-to pdf CQWW2026_CW_RBN_Comparison.docx >/dev/null)
echo done
