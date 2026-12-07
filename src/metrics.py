"""Prometheus metrics for the assistant. Names and meaning are documented in SLO.md."""
from prometheus_client import Counter, Gauge, Histogram, start_http_server

# outcome: answered (model answered), refused (model or retrieval said "I don't know"),
#          fallback (model path failed, excerpts returned instead), error (index unavailable)
REQUESTS = Counter("rag_requests_total", "Requests by outcome", ["outcome"])
LATENCY = Histogram(
    "rag_request_latency_seconds", "End-to-end request latency", buckets=(0.25, 0.5, 1, 2, 4, 8, 16, 32)
)
LLM_ATTEMPTS = Counter("rag_llm_attempts_total", "Model calls by result", ["result"])  # ok | retryable_error | fatal_error
FALLBACKS = Counter("rag_fallbacks_total", "Fallback responses by reason", ["reason"])
TOKENS = Counter("rag_tokens_total", "Tokens used", ["direction"])  # in | out
COST = Counter("rag_cost_dollars_total", "Estimated spend in dollars (needs PRICE_IN_PER_M and PRICE_OUT_PER_M)")
BUDGET_REMAINING = Gauge("rag_budget_remaining_dollars", "Spend budget left in this process")
STALE_RUNBOOKS = Gauge("rag_stale_runbooks", "Runbooks older than 90 days or without a readable Last updated date")
BREAKER_OPEN = Gauge("rag_circuit_breaker_open", "1 while the model circuit breaker is open")


def serve(port: int = 8000):
    """Expose /metrics on the given port (separate from the application port)."""
    start_http_server(port)
