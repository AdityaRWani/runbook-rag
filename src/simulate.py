"""Drive the dashboards with SIMULATED traffic (fake model, zero cost). Never used for evaluation numbers.

Cycles through phases so every panel and alert has something to show:
normal -> slow -> degraded (40% model errors) -> outage (100% errors) -> recovery.
Run: python src/simulate.py --duration 900 --rate 2     (metrics on :8000)"""
import argparse
import os
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ["RAG_FAKE_LLM"] = "1"
os.environ.setdefault("PRICE_IN_PER_M", "0.50")  # simulated cost uses the same prices as real runs
os.environ.setdefault("PRICE_OUT_PER_M", "2.50")
os.environ.setdefault("RAG_BREAKER_COOLDOWN_S", "20")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import ask  # noqa: E402
import fake_llm  # noqa: E402
import metrics  # noqa: E402
from freshness import not_fresh  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))
from run import parse_questions  # noqa: E402

PHASES = [  # name, seconds, fake model settings
    ("normal", 150, dict(fail_rate=0.0, min_latency=0.3, max_latency=1.6)),
    ("slow", 90, dict(fail_rate=0.0, min_latency=5.0, max_latency=11.0)),
    ("degraded", 90, dict(fail_rate=0.4, min_latency=0.3, max_latency=1.6)),
    ("outage", 90, dict(fail_rate=1.0, min_latency=0.1, max_latency=0.4)),
    ("recovery", 120, dict(fail_rate=0.0, min_latency=0.3, max_latency=1.6)),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--duration", type=int, default=600)
    ap.add_argument("--rate", type=float, default=2.0, help="requests per second")
    ap.add_argument("--metrics-port", type=int, default=8000)
    a = ap.parse_args()
    questions = [q["question"] for q in parse_questions(ROOT / "eval" / "questions.md")]
    metrics.serve(a.metrics_port)
    metrics.STALE_RUNBOOKS.set(len(not_fresh()))  # the two stale fixtures keep RagStaleRunbooks firing
    print(f"simulated traffic for {a.duration}s at ~{a.rate}/s; metrics on :{a.metrics_port}/metrics", flush=True)
    start, phase_i, phase_end = time.time(), -1, 0
    with ThreadPoolExecutor(max_workers=24) as pool:
        while time.time() - start < a.duration:
            t = time.time() - start
            if t >= phase_end:
                phase_i = (phase_i + 1) % len(PHASES)
                name, secs, settings = PHASES[phase_i]
                fake_llm.STATE.update(settings)
                phase_end = t + secs
                print(f"[{int(t):4d}s] phase: {name}", flush=True)
            # Retrieval is stubbed so the simulator needs no vector store; the request path is the real ask().
            pool.submit(ask.ask, random.choice(questions))
            time.sleep(random.expovariate(a.rate))
    print("done", flush=True)


if __name__ == "__main__":
    # Stub retrieval: the dashboards need request-path behaviour, not search quality.
    ask.retrieve = lambda q, *args, **kw: [
        {"file": "relay-consumer-lag.md", "section": "Steps", "text": "Run relayctl lag --group <group>."},
        {"file": "nimbus-job-stuck-running.md", "section": "Steps", "text": "Run nimbusctl status <job>."},
    ]
    main()
