"""Generate the Grafana dashboard JSON (dashboards/rag-slo.json). Edit here, then re-run:
    python ops/gen_dashboard.py
Panels follow SLO.md: availability, latency, cost, error-budget burn, breaker, budget."""
import json
from pathlib import Path

DS = {"type": "prometheus", "uid": "prometheus"}
OUT = Path(__file__).resolve().parent.parent / "dashboards" / "rag-slo.json"

AVAIL = 'sum(rate(rag_requests_total{{outcome=~"answered|refused"}}[{w}])) / sum(rate(rag_requests_total[{w}]))'
P95 = "histogram_quantile(0.95, sum(rate(rag_request_latency_seconds_bucket[5m])) by (le))"
P50 = "histogram_quantile(0.50, sum(rate(rag_request_latency_seconds_bucket[5m])) by (le))"

_id = [0]

# Fixed series colours (same hues as the results page palette): colour follows meaning, not series order.
BLUE, ORANGE, GREEN, RED, VIOLET, MAGENTA, AQUA, YELLOW = (
    "#338ced", "#e76624", "#0aac23", "#dc3c3d", "#9887ef", "#e24d8b", "#00a888", "#d28e05")


def overrides(colors):
    """colors: {series name: hex}. A name starting with ~ is a regex."""
    out = []
    for name, hexcolor in (colors or {}).items():
        matcher = {"id": "byRegexp", "options": name[1:]} if name.startswith("~") else {"id": "byName", "options": name}
        out.append({"matcher": matcher, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": hexcolor}}]})
    return out


def panel(kind, title, x, y, w, h, targets, unit="short", thresholds=None, desc="", line=False, extra=None, mappings=None, stack=False, colors=None, soft_max=None):
    _id[0] += 1
    steps = thresholds or [{"color": "green", "value": None}]
    defaults = {"unit": unit, "thresholds": {"mode": "absolute", "steps": steps}, "color": {"mode": "thresholds" if kind == "stat" else "palette-classic"}}
    if mappings:
        defaults["mappings"] = mappings
    if kind == "timeseries":
        defaults["custom"] = {"lineWidth": 2, "fillOpacity": 10, "showPoints": "never"}
        if stack:
            defaults["custom"].update({"stacking": {"mode": "normal"}, "fillOpacity": 40})
        if line:
            defaults["custom"]["thresholdsStyle"] = {"mode": "line"}
        if soft_max is not None:  # keep threshold lines in view and a zero line off the axis edge
            defaults["min"] = 0
            defaults["custom"]["axisSoftMax"] = soft_max
    p = {
        "id": _id[0], "type": kind, "title": title, "description": desc, "datasource": DS,
        "gridPos": {"x": x, "y": y, "w": w, "h": h}, "fieldConfig": {"defaults": defaults, "overrides": overrides(colors)},
        "targets": [{"refId": chr(65 + i), "expr": e, "legendFormat": lf, "datasource": DS} for i, (e, lf) in enumerate(targets)],
        "options": {"reduceOptions": {"calcs": ["lastNotNull"]}, "colorMode": "value", "graphMode": "area"} if kind == "stat"
        else {"legend": {"displayMode": "list", "placement": "bottom"}, "tooltip": {"mode": "multi"}},
    }
    if extra:
        p["options"].update(extra)
    return p


red_below = lambda t: [{"color": "red", "value": None}, {"color": "green", "value": t}]
red_above = lambda t: [{"color": "green", "value": None}, {"color": "red", "value": t}]

panels = [
    panel("stat", "Availability SLI (1h)", 0, 0, 6, 4, [(AVAIL.format(w="1h"), "")], "percentunit", red_below(0.99),
          "Share of requests handled by the model path (answered or refused). SLO: 99%."),
    panel("stat", "p95 latency (5m)", 6, 0, 6, 4, [(P95, "")], "s", red_above(8), "SLO: p95 under 8 seconds."),
    panel("stat", "Cost per 100 queries (30m)", 12, 0, 6, 4,
          [("100 * sum(rate(rag_cost_dollars_total[30m])) / sum(rate(rag_requests_total[30m]))", "")], "currencyUSD",
          red_above(0.25), "SLO: under $0.25. Needs price variables set."),
    panel("stat", "Budget remaining", 18, 0, 6, 4, [("rag_budget_remaining_dollars", "")], "currencyUSD",
          [{"color": "red", "value": None}, {"color": "yellow", "value": 0.2}, {"color": "green", "value": 0.5}],
          "Spend left before the service falls back to excerpts."),
    panel("timeseries", "Requests by outcome", 0, 4, 12, 8, [('sum by (outcome) (rate(rag_requests_total[1m]))', "{{outcome}}")], "reqps",
          desc="answered / refused / fallback / error. Fallback means the model path failed and excerpts were returned.", stack=True,
          colors={"answered": GREEN, "refused": BLUE, "fallback": ORANGE, "error": RED}),
    panel("timeseries", "Latency p50 and p95 vs SLO", 12, 4, 12, 8, [(P95, "p95"), (P50, "p50")], "s", red_above(8),
          "Dashed line = 8 s SLO.", line=True, colors={"p95": BLUE, "p50": AQUA}),
    panel("timeseries", "Error budget burn rate", 0, 12, 12, 8,
          [("(1 - " + AVAIL.format(w="5m") + ") / 0.01", "5m burn"), ("(1 - " + AVAIL.format(w="1h") + ") / 0.01", "1h burn")], "short",
          [{"color": "green", "value": None}, {"color": "orange", "value": 6}, {"color": "red", "value": 14.4}],
          "1.0 = spending the 1% error budget exactly on schedule. Alerts: fast burn 14.4, slow burn 6. A flat line at 0 means no errors in that window.",
          line=True, soft_max=20, colors={"5m burn": BLUE, "1h burn": VIOLET}),
    panel("timeseries", "Model attempts and fallbacks", 12, 12, 12, 8,
          [("sum by (result) (rate(rag_llm_attempts_total[1m]))", "attempt: {{result}}"),
           ("sum by (reason) (rate(rag_fallbacks_total[1m]))", "fallback: {{reason}}")], "ops",
          desc="Retries show as retryable_error attempts; fallbacks are grouped by reason (breaker_open, llm_failed, ...).",
          colors={"attempt: ok": GREEN, "attempt: retryable_error": YELLOW, "attempt: fatal_error": RED,
                  "fallback: breaker_open": MAGENTA, "fallback: llm_failed": VIOLET,
                  "fallback: query_cost_cap": AQUA, "fallback: budget_exhausted": ORANGE}),
    panel("stat", "Circuit breaker", 0, 20, 6, 5, [("max(rag_circuit_breaker_open)", "")], "none",
          [{"color": "green", "value": None}, {"color": "red", "value": 1}], "Open = the model is skipped and excerpts are served.",
          mappings=[{"type": "value", "options": {"0": {"text": "CLOSED"}, "1": {"text": "OPEN"}}}]),
    panel("stat", "Refusal rate (5m)", 6, 20, 6, 5,
          [('sum(rate(rag_requests_total{outcome="refused"}[5m])) / sum(rate(rag_requests_total[5m]))', "")], "percentunit",
          desc="Refusals are correct when the documents lack the answer. A sudden rise can mean retrieval broke."),
    panel("timeseries", "Tokens per second", 12, 20, 12, 5, [("sum by (direction) (rate(rag_tokens_total[1m]))", "{{direction}}")], "short",
          colors={"in": BLUE, "out": ORANGE}),
]

dashboard = {
    "uid": "runbook-rag-slo", "title": "runbook-rag: SLO overview", "tags": ["runbook-rag", "slo"],
    "timezone": "browser", "schemaVersion": 39, "version": 1, "refresh": "5s",
    "time": {"from": "now-30m", "to": "now"}, "panels": panels,
    "annotations": {"list": []}, "templating": {"list": []},
}
OUT.write_text(json.dumps(dashboard, indent=2), encoding="utf-8")
print(f"wrote {OUT} ({len(panels)} panels)")
