"""Simulated model for demos and failure injection. Enabled with RAG_FAKE_LLM=1. Costs nothing.

Real evaluation numbers never come from this module: it only drives the dashboards and the tests."""
import random
import re
import time

import httpx
from anthropic import APIConnectionError

STATE = {"fail_rate": 0.0, "min_latency": 0.3, "max_latency": 1.6, "refuse_rate": 0.12}


def call(context: str, question: str):
    from ask import REFUSAL  # imported late: ask imports this module

    time.sleep(random.uniform(STATE["min_latency"], STATE["max_latency"]))
    if random.random() < STATE["fail_rate"]:
        raise APIConnectionError(request=httpx.Request("POST", "https://simulated.invalid/v1/messages"))
    tokens_in = (len(context) + len(question)) // 4 + 150
    if random.random() < STATE["refuse_rate"]:
        return REFUSAL, tokens_in, 12
    m = re.search(r"\[([\w\-.]+\.md)\]", context)
    source = m.group(1) if m else "unknown.md"
    return f"Simulated answer. See [{source}].", tokens_in, random.randint(60, 200)
