"""Build docs/ for GitHub Pages: a standalone copy of web/index.html.

web/index.html is written for the Claude data-page runtime, which supplies d3, the `dash` helpers and the theme
tokens. This script wraps the same page with a small stand-in for those (d3 from cdnjs, JSON loading from data/,
light and dark tokens) so it runs as a plain static site. Re-run after 08_web_data.py.
"""
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[1]
WEB, DOCS = ROOT / "web", ROOT / "docs"
(DOCS / "data").mkdir(parents=True, exist_ok=True)
for f in (WEB / "data").glob("*.json"):
    shutil.copy(f, DOCS / "data" / f.name)
for f in ["CQWW2026_CW_RBN_Comparison.pdf", "CQWW2026_CW_RBN_Comparison_Tables.xlsx"]:
    shutil.copy(ROOT / "report" / f, DOCS / f)

body = (WEB / "index.html").read_text()
body = "\n".join(l for l in body.splitlines() if not l.startswith("<meta name=\"dash-"))

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Heard From the Desert: CQWW CW 2026 RBN comparison</title>
<meta name="description" content="How the Reverse Beacon Network heard N2IC, ND7K, K6LL and K1DG in the 2026 CQ World Wide DX Contest, CW.">
<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>
<style>
  :root {
    --color-fg: #1b1b19; --color-fg-muted: #5c5b56; --color-bg: #fcfcfb; --color-panel: #ffffff;
    --color-border-line: #e3e2dc; --color-ok: #1f7a3a; --color-warn: #a86300; --color-bad: #b42318;
    --cds-text-secondary: #5c5b56; --cds-chart-grid: #ebeae5; --cds-chart-axis: #b9b8b1; --cds-chart-reference: #8a8984;
    --cds-chart-muted: #a9a8a2; --cds-surface-popover: #ffffff; --cds-border: #dcdbd5; --cds-shadow-popover: 0 4px 16px rgba(0,0,0,.12);
    --font-anthropic-sans: system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    --font-anthropic-serif: Georgia, "Times New Roman", serif;
    --cds-font-size-caption: 12px; --cds-font-size-body: 15px; --cds-font-size-heading: 17px; --cds-font-size-title: 22px;
    --cds-font-weight-medium: 600;
    --cds-gap-xs: 4px; --cds-gap-sm: 8px; --cds-gap-md: 12px; --cds-gap-lg: 20px; --cds-gap-xl: 36px;
    --cds-pad-sm: 6px; --cds-pad-md: 10px; --cds-pad-lg: 16px; --cds-radius: 8px;
    color-scheme: light;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --color-fg: #f0efec; --color-fg-muted: #b5b4ab; --color-bg: #1a1a19; --color-panel: #232321;
      --color-border-line: #383834; --color-bad: #f07167; --cds-text-secondary: #b5b4ab; --cds-chart-grid: #2e2e2b;
      --cds-chart-axis: #55554f; --cds-chart-reference: #85847d; --cds-chart-muted: #6b6a64;
      --cds-surface-popover: #2a2a28; --cds-border: #44443f; --cds-shadow-popover: 0 4px 16px rgba(0,0,0,.5);
      color-scheme: dark;
    }
  }
  body { margin: 0; background: var(--color-bg); color: var(--color-fg); font-family: var(--font-anthropic-sans);
         padding: 32px max(16px, env(safe-area-inset-right, 0px)) 48px max(16px, env(safe-area-inset-left, 0px)); }
  .dash-skeleton { color: transparent !important; background: var(--color-border-line); border-radius: 4px; min-width: 2.5em; display: inline-block; }
  .dash-select { font: inherit; font-size: var(--cds-font-size-body); padding: 6px 10px; border-radius: var(--cds-radius);
                 border: 1px solid var(--color-border-line); background-color: var(--color-panel); color: var(--color-fg); }
  .pg-foot { max-width: 1040px; margin: 40px auto 0; font-size: 13px; color: var(--color-fg-muted); line-height: 1.5; }
  .pg-foot a { color: inherit; }
</style>
<script>
  // Stand-in for the data-page runtime: loads data/<id>.json ({rows}) and runs registered drawings.
  window.dash = (() => {
    const light = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#008300', '#6250d6', '#e34948'];
    const dark = ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181', '#0ca30c', '#9085e9', '#e66767'];
    const mq = matchMedia('(prefers-color-scheme: dark)');
    const store = {}, draws = {};
    const api = {
      colors: mq.matches ? dark : light,
      data(id) {
        if (!store[id]) {
          store[id] = {status: 'loading', data: []};
          fetch(`data/${id}.json`).then((r) => r.json()).then((j) => { store[id] = {status: 'ok', data: j.rows}; run(); })
            .catch(() => { store[id] = {status: 'error', data: []}; run(); });
        }
        return store[id];
      },
      draw(name, fn) {
        if (fn) { draws[name] = fn; return; }
        document.querySelectorAll(`[data-draw="${name}"]`).forEach((el) => draws[name] && draws[name](el));
      },
    };
    function run() { Object.keys(draws).forEach((n) => api.draw(n)); }
    let w = 0;
    addEventListener('resize', () => { if (innerWidth !== w) { w = innerWidth; run(); } });
    mq.addEventListener('change', () => { api.colors = mq.matches ? dark : light;
      document.querySelectorAll('.hd-sw[data-call]').forEach((s) => { s.style.background = HD.col(s.dataset.call); });
      document.querySelectorAll('.hd-sw[data-band]').forEach((s) => { s.style.background = HD.bandCol(s.dataset.band); });
      run(); });
    addEventListener('DOMContentLoaded', () => { w = innerWidth; run(); });
    return api;
  })();
</script>
</head>
<body>
"""

FOOT = """
<footer class="pg-foot">
  Downloads: <a href="CQWW2026_CW_RBN_Comparison.pdf">full report (PDF)</a> ·
  <a href="CQWW2026_CW_RBN_Comparison_Tables.xlsx">all tables (Excel)</a> ·
  <a href="https://github.com/rusk2ua/cqww-cw-2026-analysis">source and data on GitHub</a>.
  Analysis by Rus Healy, K2UA, from Reverse Beacon Network data.
</footer>
</body>
</html>
"""

(DOCS / "index.html").write_text(HEAD + body + FOOT)
(DOCS / ".nojekyll").write_text("")
print("wrote", DOCS / "index.html")
