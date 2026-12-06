"""Failure-injection tests. No network, no API key, no cost.

Run from the repo root:  .venv\\Scripts\\python -m unittest discover -s tests -v
Each test breaks something on purpose and checks the service degrades as SLO.md promises."""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import ask  # noqa: E402
from anthropic import APIConnectionError, AuthenticationError  # noqa: E402
from reliability import Budget, CircuitBreaker  # noqa: E402

CHUNKS = [
    {"file": "relay-consumer-lag.md", "section": "Steps", "text": "Run relayctl lag --group <group>."},
    {"file": "relay-consumer-lag.md", "section": "Escalation", "text": "Page the messaging team."},
]
CONN_ERR = APIConnectionError(request=httpx.Request("POST", "https://x.invalid"))
AUTH_ERR = AuthenticationError("bad key", response=httpx.Response(401, request=httpx.Request("POST", "https://x.invalid")), body=None)


class Base(unittest.TestCase):
    def setUp(self):
        self.patches = [
            mock.patch.object(ask, "retrieve", return_value=CHUNKS),
            mock.patch.object(ask, "BASE_DELAY", 0.0),  # no real sleeping in tests
            mock.patch.object(ask, "BREAKER", CircuitBreaker(threshold=3, cooldown_s=30)),
            mock.patch.object(ask, "BUDGET", Budget(1.0)),
            mock.patch.dict(os.environ, {"PRICE_IN_PER_M": "0.50", "PRICE_OUT_PER_M": "2.50"}),
        ]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)


class RetryTests(Base):
    def test_transient_errors_are_retried_then_succeed(self):
        calls = mock.Mock(side_effect=[CONN_ERR, CONN_ERR, ("Do X. [relay-consumer-lag.md]", 500, 40)])
        with mock.patch.object(ask, "_llm_call", calls):
            r = ask.ask("how do I check lag?")
        self.assertEqual(r["outcome"], "answered")
        self.assertEqual(r["attempts"], 3)
        self.assertEqual(calls.call_count, 3)
        self.assertEqual(r["cited"], ["relay-consumer-lag.md"])

    def test_all_attempts_fail_returns_fallback_not_an_error(self):
        calls = mock.Mock(side_effect=CONN_ERR)
        with mock.patch.object(ask, "_llm_call", calls):
            r = ask.ask("how do I check lag?")
        self.assertEqual(r["outcome"], "fallback")
        self.assertEqual(calls.call_count, ask.MAX_ATTEMPTS)
        self.assertIn("relay-consumer-lag.md", r["answer"])  # the caller still gets runbook excerpts
        self.assertIn("llm_failed", r["reason"])

    def test_non_retryable_error_is_not_retried(self):
        calls = mock.Mock(side_effect=AUTH_ERR)
        with mock.patch.object(ask, "_llm_call", calls):
            r = ask.ask("how do I check lag?")
        self.assertEqual(calls.call_count, 1)  # a bad key will not fix itself on retry
        self.assertEqual(r["outcome"], "fallback")


class BreakerTests(Base):
    def test_breaker_opens_and_skips_the_model(self):
        calls = mock.Mock(side_effect=CONN_ERR)
        with mock.patch.object(ask, "_llm_call", calls):
            for _ in range(3):
                ask.ask("q")
            used = calls.call_count
            r = ask.ask("q")  # breaker is open now
        self.assertEqual(r["reason"], "breaker_open")
        self.assertEqual(r["outcome"], "fallback")
        self.assertEqual(calls.call_count, used)  # no further model calls while open

    def test_breaker_allows_one_trial_after_cooldown_and_closes_on_success(self):
        now = [1000.0]
        br = CircuitBreaker(threshold=2, cooldown_s=30, clock=lambda: now[0])
        br.record(False); br.record(False)
        self.assertFalse(br.allow())
        now[0] += 31
        self.assertTrue(br.allow())   # the single trial
        self.assertFalse(br.allow())  # a second request waits for the trial's result
        br.record(True)
        self.assertTrue(br.allow())
        self.assertFalse(br.is_open)


class CostTests(Base):
    def test_budget_exhausted_falls_back_without_calling_the_model(self):
        calls = mock.Mock()
        with mock.patch.object(ask, "_llm_call", calls), mock.patch.object(ask, "BUDGET", Budget(0.001)):
            r = ask.ask("q")
        self.assertEqual(r["reason"], "budget_exhausted")
        calls.assert_not_called()

    def test_per_query_cost_cap(self):
        calls = mock.Mock()
        with mock.patch.object(ask, "_llm_call", calls), mock.patch.object(ask, "MAX_COST_PER_QUERY", 0.0001):
            r = ask.ask("q")
        self.assertEqual(r["reason"], "query_cost_cap")
        calls.assert_not_called()

    def test_spend_is_tracked_against_the_budget(self):
        budget = Budget(1.0)
        with mock.patch.object(ask, "_llm_call", return_value=("ok [relay-consumer-lag.md]", 1_000_000, 0)), \
             mock.patch.object(ask, "BUDGET", budget), mock.patch.object(ask, "MAX_COST_PER_QUERY", 10.0):
            r = ask.ask("q")
        self.assertAlmostEqual(r["cost_usd"], 0.5)  # 1M input tokens at $0.50 per million
        self.assertAlmostEqual(budget.remaining(), 0.5)


class DataPathTests(Base):
    def test_empty_retrieval_refuses_without_calling_the_model(self):
        calls = mock.Mock()
        with mock.patch.object(ask, "retrieve", return_value=[]), mock.patch.object(ask, "_llm_call", calls):
            r = ask.ask("q")
        self.assertEqual(r["outcome"], "refused")
        calls.assert_not_called()

    def test_index_failure_returns_an_error_outcome_not_a_crash(self):
        with mock.patch.object(ask, "retrieve", side_effect=RuntimeError("index missing")):
            r = ask.ask("q")
        self.assertEqual(r["outcome"], "error")
        self.assertIn("unavailable", r["answer"])

    def test_model_refusal_is_reported_as_refused(self):
        with mock.patch.object(ask, "_llm_call", return_value=(ask.REFUSAL, 400, 12)):
            r = ask.ask("who is on call tonight?")
        self.assertEqual(r["outcome"], "refused")
        self.assertTrue(r["refused"])


if __name__ == "__main__":
    unittest.main()
