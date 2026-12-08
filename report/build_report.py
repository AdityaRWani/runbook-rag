"""Build the static results page (docs/index.html) from the evaluation data files.

Reads: eval/history.csv, eval/retrieval_experiments.json, eval/section_experiments.json,
eval/failure_analysis.json. Writes: docs/index.html (self-contained: no network, no JS).
Run: python report/build_report.py
"""
import csv
import html
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "eval"
OUT = ROOT / "docs" / "index.html"

# SLO targets, mirrored from SLO.md.
SLOS = [
    ("Answer accuracy", "accuracy", 0.85, ">=", "85% or more"),
    ("Safe refusal", "refusal", 1.00, ">=", "100%"),
    ("Latency p95", "p95_s", 8.0, "<", "under 8 s"),
    ("Cost per 100 queries", "cost_per_100q", 0.25, "<", "under $0.25"),
]

esc = html.escape


def pct(x):
    return f"{round(x * 100)}%"


def load():
    with open(EVAL / "history.csv", encoding="utf-8") as f:
        history = list(csv.DictReader(f))
    ret = json.loads((EVAL / "retrieval_experiments.json").read_text(encoding="utf-8"))
    sec = json.loads((EVAL / "section_experiments.json").read_text(encoding="utf-8"))
    fail = json.loads((EVAL / "failure_analysis.json").read_text(encoding="utf-8"))
    return history, ret, sec, fail


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def meets(value, op, target):
    if value is None:
        return None
    return value >= target if op == ">=" else value < target


def slo_tiles(last):
    tiles = []
    for name, key, target, op, text in SLOS:
        v = num(last[key])
        ok = meets(v, op, target)
        if key in ("accuracy", "refusal"):
            shown = pct(v)
        elif key == "p95_s":
            shown = f"{v:.1f} s"
        else:
            shown = f"${v:.2f}" if v is not None else "n/a"
        icon, label, cls = ("&#10003;", "Meets target", "ok") if ok else ("!", "Below target", "warn")
        if ok is None:
            icon, label, cls = ("?", "Not measured", "warn")
        tiles.append(
            f'<div class="tile"><div class="tile-label">{esc(name)}</div>'
            f'<div class="tile-value">{esc(shown)}</div>'
            f'<div class="tile-status"><span class="icon {cls}" aria-hidden="true">{icon}</span>'
            f'{label} <span class="muted">(target {esc(text)})</span></div></div>'
        )
    return '<div class="tiles">' + "".join(tiles) + "</div>"


def bar_path(x, y, w, h, r=4):
    """Bar growing from a square baseline edge, with a rounded data end."""
    if w <= r:
        return f"M{x},{y}h{max(w, 0.5)}v{h}h-{max(w, 0.5)}z"
    return (f"M{x},{y}h{w - r}a{r},{r} 0 0 1 {r},{r}v{h - 2 * r}a{r},{r} 0 0 1 -{r},{r}h-{w - r}z")


def hbar_chart(rows, series, label, label_w=255, width=760):
    """rows: [(row label, [values 0..1], tooltip lines)]; series: [(name, css var)]."""
    n = len(series)
    bar_h = 16 if n == 1 else 14
    row_h = 32 if n == 1 else 46
    top, axis_h = 8, 26
    plot_x, plot_w = label_w, width - label_w - 60
    height = top + row_h * len(rows) + axis_h
    out = [f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(label)}">']
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        x = plot_x + plot_w * t
        out.append(f'<line class="grid" x1="{x}" y1="{top}" x2="{x}" y2="{height - axis_h}"/>')
        out.append(f'<text class="tick" x="{x}" y="{height - 8}" text-anchor="middle">{int(t * 100)}%</text>')
    for i, (name, vals, tip) in enumerate(rows):
        y0 = top + i * row_h
        out.append(f'<g class="row"><title>{esc(name)}: {esc(tip)}</title>')
        out.append(f'<text class="rowlabel" x="0" y="{y0 + row_h / 2 + 4}">{esc(name)}</text>')
        for j, v in enumerate(vals):
            by = y0 + (row_h - (bar_h * n + 2 * (n - 1))) / 2 + j * (bar_h + 2)
            w = plot_w * v
            out.append(f'<path class="bar s{j + 1}" d="{bar_path(plot_x, by, w, bar_h)}"/>')
            out.append(f'<text class="value" x="{plot_x + w + 6}" y="{by + bar_h / 2 + 4}">{pct(v)}</text>')
        out.append("</g>")
    out.append("</svg>")
    return "".join(out)


def legend(series):
    items = "".join(f'<span class="key"><span class="swatch s{i + 1}"></span>{esc(n)}</span>' for i, (n, _) in enumerate(series))
    return f'<div class="legend">{items}</div>'


def table(headers, rows, cls=""):
    th = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'


def build():
    history, ret, sec, fail = load()
    main = [r for r in history if not r["eval_set"].startswith("heldout")]
    held = [r for r in history if r["eval_set"].startswith("heldout")]
    last = main[-1]
    if held:
        h = held[-1]
        heldout = (f"<p>Scored once on {esc(h['date'])} ({esc(h['eval_set'])}): accuracy <b>{pct(num(h['accuracy']))}</b>, "
                   f"refusal <b>{pct(num(h['refusal']))}</b>. Compare with {pct(num(last['accuracy']))} on the set the system was "
                   f"tuned against. No overfitting gap showed, but this is only 8 answerable single-fact questions, so it shows the fix generalised, not that accuracy is 100%.</p>")
    else:
        heldout = ("<p>10 new questions about documents the tuning questions never touched. They were committed before "
                   "their first run, and will be scored once with no changes made in response. Not scored yet.</p>")

    # Run history table
    hist_rows = []
    for r in history:
        cost = num(r["cost_per_100q"])
        hist_rows.append([esc(r["date"]), esc(r["change"]), esc(r["eval_set"]), pct(num(r["accuracy"])),
                          pct(num(r["refusal"])), f'{num(r["p95_s"]):.1f} s', f"${cost:.2f}" if cost is not None else "n/a"])
    hist_tbl = table(["Date", "Change", "Eval set", "Accuracy", "Refusal", "p95", "Cost / 100 q"], hist_rows, "num")

    # Experiment 1: file recall by number of chunks / cap
    ser1 = [("Answer file retrieved (recall)", "--s1")]
    rows1 = [(e["experiment"], [e["file_recall"]],
              f'{pct(e["file_recall"])} recall, {e["avg_files"]:.1f} distinct files, {e["avg_chars"]} characters of context')
             for e in ret]
    chart1 = hbar_chart(rows1, ser1, "File recall by retrieval strategy")
    tbl1 = table(["Strategy", "Recall", "Distinct files", "Context (chars)", "Missed"],
                 [[esc(e["experiment"]), pct(e["file_recall"]), f'{e["avg_files"]:.1f}', str(e["avg_chars"]),
                   esc(", ".join(e["misses"]) or "none")] for e in ret], "num")

    # Experiment 2: file vs section recall
    ser2 = [("Right file retrieved", "--s1"), ("Right section retrieved", "--s2")]
    rows2 = [(e["experiment"], [e["file_recall"], e["section_recall"]],
              f'file {pct(e["file_recall"])}, section {pct(e["section_recall"])}, {e["avg_chars"]} characters')
             for e in sec]
    chart2 = hbar_chart(rows2, ser2, "File recall and section recall by strategy")
    tbl2 = table(["Strategy", "File recall", "Section recall", "Context (chars)", "Section misses"],
                 [[esc(e["experiment"]), pct(e["file_recall"]), pct(e["section_recall"]), str(e["avg_chars"]),
                   esc(", ".join(e["section_misses"]) or "none")] for e in sec], "num")

    fail_tbl = table(["Question", "Type", "What happened", "Action"],
                     [[esc(f["id"]), esc(f["type"]), esc(f["what"]), esc(f["action"])] for f in fail["failures"]], "wrap")

    first, now = main[0], main[-1]
    missed = [name for name, key, target, op, _ in SLOS if meets(num(last[key]), op, target) is not True]
    slo_note = ("All four SLOs are met." if not missed else
                f"{len(SLOS) - len(missed)} of {len(SLOS)} SLOs are met. Not yet met: {', '.join(missed).lower()}.")
    return PAGE.format(
        css=CSS,
        slo_note=esc(slo_note), heldout=heldout,
        tiles=slo_tiles(last),
        last_note=esc(f'Latest run: {last["change"]} ({last["date"]}, eval set {last["eval_set"]}).'),
        hist_tbl=hist_tbl,
        first_acc=pct(num(first["accuracy"])), now_acc=pct(num(now["accuracy"])),
        chart1=chart1, tbl1=tbl1,
        legend2=legend(ser2), chart2=chart2, tbl2=tbl2,
        fail_tbl=fail_tbl, fail_run=esc(fail["run"]), fail_count=len(fail["failures"]), fail_note=esc(fail.get("note", "")),
        built=date.today().isoformat(),
    )


CSS = """
:root{color-scheme:light dark;--page:#f9f9f9;--surface:#ffffff;--ink:#191919;--ink2:#666666;--grid:#e7e7e7;--axis:#c2c2c2;
--s1:#257de0;--s2:#f47230;--good:#0aac23;--warn:#fbb315;--ring:rgba(11,11,11,.10);--okink:#006c10}
@media (prefers-color-scheme:dark){:root{--page:#0b0b0b;--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;
--s1:#338ced;--s2:#e76624;--ring:rgba(255,255,255,.10);--okink:#53c556}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:860px;margin:0 auto;padding:32px 20px 64px}
h1{font-size:28px;line-height:1.2;margin:0 0 8px}
h2{font-size:20px;margin:40px 0 6px}
p{margin:8px 0}
.muted{color:var(--ink2)}
.lede{color:var(--ink2);font-size:16px}
.card{background:var(--surface);border:1px solid var(--ring);border-radius:10px;padding:18px 20px;margin:14px 0}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:16px 0}
.tile{background:var(--surface);border:1px solid var(--ring);border-radius:10px;padding:14px 16px}
.tile-label{color:var(--ink2);font-size:13px}
.tile-value{font-size:30px;font-weight:600;margin:2px 0 4px}
.tile-status{font-size:13px}
.icon{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;border-radius:50%;margin-right:6px;font-size:12px;font-weight:700;color:#0b0b0b}
.icon.ok{background:var(--good)}.icon.warn{background:var(--warn)}
svg.chart{width:100%;height:auto;display:block}
.grid{stroke:var(--grid);stroke-width:1}
.tick{fill:var(--ink2);font-size:11px}
.rowlabel{fill:var(--ink);font-size:12.5px}
.value{fill:var(--ink);font-size:12px}
.bar{transition:opacity .12s}.row:hover .bar{opacity:.8}.row:hover .rowlabel{font-weight:600}
.bar.s1{fill:var(--s1)}.bar.s2{fill:var(--s2)}
.legend{display:flex;gap:18px;font-size:13px;margin:6px 0 2px}
.key{display:inline-flex;align-items:center;gap:6px}
.swatch{width:12px;height:12px;border-radius:3px;display:inline-block}.swatch.s1{background:var(--s1)}.swatch.s2{background:var(--s2)}
table{border-collapse:collapse;width:100%;font-size:13.5px;margin:8px 0}
th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--grid);vertical-align:top}
th{color:var(--ink2);font-weight:600;font-size:12.5px}
table.num td:not(:first-child),table.num th:not(:first-child){font-variant-numeric:tabular-nums}
details{margin:8px 0}summary{cursor:pointer;color:var(--ink2);font-size:13px}
ul{padding-left:20px}li{margin:4px 0}
code{font:13px ui-monospace,Consolas,monospace;background:var(--grid);padding:1px 5px;border-radius:4px}
footer{margin-top:40px;color:var(--ink2);font-size:13px}
@media (max-width:560px){.tile-value{font-size:26px}}
"""

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>runbook-rag: a RAG assistant run like a production service</title>
<style>{css}</style></head><body><main>

<h1>runbook-rag: a RAG assistant run like a production service</h1>
<p class="lede">An on-call assistant that answers "what do I do when X fails?" from runbooks and post-incident
reviews, cites its sources, and refuses when the documents do not hold the answer. It is measured against an
evaluation set and service level objectives (SLOs), the way a production service would be.
All data is synthetic: fictional systems, no real incidents.</p>

<h2>Status against the SLOs</h2>
<p class="muted">{last_note}</p>
{tiles}
<p>{slo_note}</p>

<h2>How the score moved</h2>
<div class="card">
{hist_tbl}
<p class="muted">Accuracy went from {first_acc} to {now_acc}. Not strictly like for like: the first run used eval
set v1, in which five expected answers asked for more than the question did, so I trimmed them (v2). All rows are
kept so the changes stay visible. Cost and latency are well inside their targets.</p>
</div>

<h2>Experiment 1: how many chunks to retrieve?</h2>
<p>The retriever ranks 119 chunks by similarity and gives the top few to the model. With 4 chunks, the results
came from only 1.4 different files on average: one file's sections filled the whole list and crowded out
the second file a question needed. A bigger k helps but costs context. Capping chunks per file
reaches the same recall at about half the context of k = 8.</p>
<div class="card">
{chart1}
<details><summary>Table view</summary>{tbl1}</details>
</div>

<h2>Experiment 2: right file, wrong part of it</h2>
<p>File recall hid a problem. After the per-file cap, the right file was often retrieved without the section
that holds the answer (for example, Steps or Escalation). This chart adds a stricter metric:
whether the labelled section was retrieved. Adding the key sections of the top file lifts section
recall from 76% to 92% for about 50% more context.</p>
<div class="card">
{legend2}
{chart2}
<details><summary>Table view</summary>{tbl2}</details>
<p>Scored with the model, this setting moved accuracy from 80% to 92%: Q18 and Q19, the two failures it was built
to fix, now pass. <b>Caveat:</b> I designed the fix after seeing those failures, so 92% is measured on the questions
it was tuned on. The held-out set (below) is the real test.</p>
<p class="muted">The section labels are mine and deliberately conservative: an answer can be right from a different
section.</p>
</div>

<h2>Held-out check</h2>
<div class="card">{heldout}</div>

<h2>What still fails</h2>
<p>{fail_count} failures in the latest scored run ({fail_run}). {fail_note}</p>
<div class="card">{fail_tbl}</div>

<h2>Reliability layer</h2>
<p>The assistant is built to degrade, not fail. Details and targets are in <code>SLO.md</code>; the behaviour is
covered by 11 failure-injection tests that run without network or cost.</p>
<ul>
<li><b>Retries with backoff</b> for timeouts, rate limits and server errors only. With the model failing 40% of the
time in a simulated run, retries absorbed almost all of it (1 fallback in 40 requests).</li>
<li><b>Circuit breaker:</b> after 3 failed requests the model is skipped and the caller gets the most relevant runbook
excerpts, so an outage looks like a degraded answer, not an error.</li>
<li><b>Spend caps</b> per query and per process, and a fallback when they are hit.</li>
<li><b>Prometheus metrics and a Grafana dashboard</b> with SLO panels and multi-window burn-rate alerts are defined in
<code>ops/</code> and <code>dashboards/</code>. The traffic shown there is simulated and labelled as such.</li>
</ul>

<figure>
<img src="img/dashboard-outage.jpg" alt="Grafana SLO dashboard during a simulated outage" style="width:100%;border-radius:8px">
<figcaption class="muted">Grafana during a simulated outage (fake model, zero cost, not evaluation data). The breaker opens,
requests fall back to excerpts, and the burn rates cross the alert thresholds. Series colours have since been fixed by meaning.</figcaption>
</figure>
<figure>
<img src="img/prometheus-dashboard-outage.jpg" alt="Prometheus alerts for the same run" style="width:100%;border-radius:8px">
<figcaption class="muted">Prometheus alerts during a simulated run: the stale-runbook alert is firing (2 runbooks past the 90-day freshness SLO, stale on purpose as test fixtures), slow burn and p95 latency are pending.</figcaption>
</figure>

<h2>What I learned</h2>
<ul>
<li><b>Measure retrieval and answers separately.</b> The retriever and the model fail in different ways, and a
single accuracy number hides which one broke.</li>
<li><b>A fix can move the failure.</b> The per-file cap solved crowding and then cut out answer sections. File
recall could not see it. Section recall and the full evaluation could.</li>
<li><b>Be careful with your own test set.</b> Over-specified expected answers made the assistant look worse
than it was. Fixing them once was fair. Fixing them repeatedly would be overfitting, so new questions go
in a held-out set.</li>
<li><b>Refusal is a feature.</b> All 5 unanswerable questions were refused with nothing invented.</li>
</ul>

<h2>Limits</h2>
<ul>
<li>30 questions: one question moves a score by about 3 to 4 points, so small differences are suggestive, not proven.</li>
<li>Synthetic data from one author. Real runbooks are messier.</li>
<li>One run per setting, no repeat runs, so run-to-run variation is not measured yet.</li>
<li>The held-out set is small (8 answerable questions) and easier than the tuned set. Next: a harder heldout-v2, and sub-query retrieval for two-system questions (Q12).</li>
</ul>

<footer>Built {built} from <code>eval/history.csv</code> and the experiment files by <code>report/build_report.py</code>.
Rebuild with <code>python report/build_report.py</code>. Page uses no scripts and makes no network requests.</footer>
</main></body></html>
"""

if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build(), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
