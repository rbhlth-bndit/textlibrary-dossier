"""Render the dossier set as one static HTML page. Standard library only.

The page is deliberately provenance-first: the anchors table sits beside the
prose, so a reader can see the evidence before reading the claim. No JavaScript,
no external requests, no build step.
"""

from __future__ import annotations

import html
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dossier_lib import estimate_tokens, parse_dossier  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "index.html"


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""))


def anchor_rows(fm: dict) -> str:
    rows = []
    for a in fm.get("anchors", []):
        rows.append(
            "<tr>"
            f'<td class="mono">{esc(a.get("id"))}</td>'
            f"<td>{esc(a.get('claim'))}</td>"
            f'<td class="mono quote">{esc(a.get("quote"))}</td>'
            f'<td class="mono muted">{esc(a.get("locator"))}</td>'
            "</tr>"
        )
    return "\n".join(rows)


def dossier_section(path: Path) -> str:
    fm, body = parse_dossier(path)
    cov = fm.get("coverage") or {}
    cov_line = ""
    if cov:
        try:
            retained = int(cov.get("retained"))
            total = int(cov.get("total"))
        except (TypeError, ValueError):
            retained = total = 0
        pct = round(100 * retained / total) if total else 0
        cov_line = (
            f'<div class="cov"><div class="bar" style="width:{pct}%"></div>'
            f'<span>{esc(retained)} of {esc(total)} source entries carried ({pct}%)</span></div>'
        )
    src = fm.get("source") or {}
    return f"""
<section>
  <div class="head">
    <div>
      <h2>{esc(fm.get('title'))}</h2>
      <div class="meta">
        <span class="pill">{esc(fm.get('status'))}</span>
        <span>{esc(fm.get('class'))}</span>
        <span>{esc(fm.get('domain'))}</span>
        <span class="mono muted">{esc(fm.get('id'))}</span>
      </div>
    </div>
    <div class="size mono">{estimate_tokens(path.read_text(encoding='utf-8'))} est. tokens</div>
  </div>
  {cov_line}
  <div class="cols">
    <div class="prose"><pre>{esc(body.strip())}</pre></div>
    <div class="evidence">
      <h3>Evidence</h3>
      <table>
        <thead><tr><th>id</th><th>claim</th><th>quoted source</th><th>locator</th></tr></thead>
        <tbody>{anchor_rows(fm)}</tbody>
      </table>
      <p class="muted small">Snapshot: <span class="mono">{esc(src.get('snapshot'))}</span><br>
      sha256 <span class="mono">{esc(str(src.get('sha256'))[:16])}…</span><br>
      commit <span class="mono">{esc(str(fm.get('commit_sha'))[:12])}…</span></p>
    </div>
  </div>
</section>"""


def main() -> int:
    dossiers = sorted(p for p in (ROOT / "dossiers").glob("*.md"))
    if not dossiers:
        print("no dossiers to render", file=sys.stderr)
        return 1
    sections = "\n".join(dossier_section(p) for p in dossiers)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    page = f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TextLibrary — dossier set</title>
<style>
  :root {{ --bg:#0e1116; --panel:#151a21; --line:#232a33; --text:#e6e9ee; --muted:#8b95a5; --accent:#7fb2ff; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--text);
         font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }}
  .wrap {{ max-width:1180px; margin:0 auto; padding:48px 24px 96px; }}
  h1 {{ font-size:30px; margin:0 0 6px; letter-spacing:-.02em; }}
  .lede {{ color:var(--muted); max-width:62ch; margin-bottom:8px; }}
  section {{ border-top:1px solid var(--line); margin-top:44px; padding-top:28px; }}
  .head {{ display:flex; justify-content:space-between; gap:24px; align-items:baseline; }}
  h2 {{ font-size:21px; margin:0 0 6px; letter-spacing:-.01em; max-width:70ch; }}
  .meta {{ color:var(--muted); font-size:13px; display:flex; gap:14px; flex-wrap:wrap; }}
  .pill {{ border:1px solid currentColor; border-radius:999px; padding:0 8px; color:#59c17a; }}
  .size {{ color:var(--muted); white-space:nowrap; }}
  .cols {{ display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1.1fr); gap:24px; margin-top:18px; }}
  @media (max-width:900px) {{ .cols {{ grid-template-columns:1fr; }} }}
  pre {{ margin:0; white-space:pre-wrap; font:14px/1.65 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
         background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:16px; }}
  table {{ width:100%; border-collapse:collapse; background:var(--panel); border:1px solid var(--line);
           border-radius:10px; overflow:hidden; font-size:13px; }}
  th, td {{ text-align:left; padding:8px 10px; border-bottom:1px solid var(--line); vertical-align:top; }}
  th {{ font-size:11px; text-transform:uppercase; letter-spacing:.07em; color:var(--muted); }}
  tr:last-child td {{ border-bottom:none; }}
  .mono {{ font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:12px; }}
  .muted {{ color:var(--muted); }} .small {{ font-size:12px; }}
  .quote {{ max-width:34ch; }}
  h3 {{ font-size:12px; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); margin:0 0 10px; }}
  .cov {{ position:relative; height:26px; background:var(--panel); border:1px solid var(--line);
          border-radius:8px; margin-top:16px; overflow:hidden; }}
  .cov .bar {{ position:absolute; inset:0 auto 0 0; background:#1f3350; }}
  .cov span {{ position:relative; display:block; padding:3px 10px; font-size:12px; color:var(--muted); }}
  footer {{ margin-top:56px; color:var(--muted); font-size:12px; }}
</style>
</head><body><div class="wrap">
<h1>TextLibrary — dossier set</h1>
<p class="lede">Each dossier compresses one pinned source into a decision-sized artifact. Every claim
cites an anchor; every anchor quotes a committed snapshot by line range. Verified offline with
<code>accept.py</code>; scored against held-out questions written before the dossier existed.</p>
<p class="lede muted">Rendered {stamp}. Sources remain the property of their authors; each dossier
names its source, retrieval date and sha256.</p>
{sections}
<footer>Generated by tools/render_site.py — one file, no external requests.</footer>
</div></body></html>"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
