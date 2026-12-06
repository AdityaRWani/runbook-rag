"""Reliability building blocks: retries with backoff, a circuit breaker, and a spend budget."""
import os
import random
import threading
import time


def _prices():
    pin, pout = os.getenv("PRICE_IN_PER_M"), os.getenv("PRICE_OUT_PER_M")
    return (float(pin), float(pout)) if pin and pout else None


def cost_usd(tokens_in: int, tokens_out: int):
    """Dollar cost of a call, or None when prices are not configured."""
    p = _prices()
    return None if p is None else (tokens_in * p[0] + tokens_out * p[1]) / 1e6


def estimate_cost(chars_in: int, max_tokens_out: int):
    """Worst-case cost before calling: about 4 characters per input token, full output allowance."""
    return cost_usd(chars_in // 4, max_tokens_out)


def call_with_retries(fn, retryable, attempts=3, base_delay=0.5, deadline_s=20.0,
                      on_attempt=None, sleep=time.sleep, clock=time.monotonic):
    """Run fn(). Retry only `retryable` errors, with exponential backoff and jitter, never past the deadline.

    Returns (result, attempts_used). Raises the last error when attempts or the deadline run out.
    on_attempt(label) is called per attempt with ok | retryable_error | fatal_error."""
    start = clock()
    for n in range(1, attempts + 1):
        try:
            result = fn()
            if on_attempt:
                on_attempt("ok")
            return result, n
        except retryable:
            if on_attempt:
                on_attempt("retryable_error")
            delay = base_delay * (2 ** (n - 1)) * random.uniform(0.5, 1.5)
            if n == attempts or clock() - start + delay > deadline_s:
                raise
            sleep(delay)
        except Exception:
            if on_attempt:
                on_attempt("fatal_error")
            raise


class CircuitBreaker:
    """Opens after `threshold` consecutive failed requests, stays open for `cooldown_s`, then lets one trial through."""

    def __init__(self, threshold=3, cooldown_s=30.0, on_change=None, clock=time.monotonic):
        self.threshold, self.cooldown_s, self.on_change, self.clock = threshold, cooldown_s, on_change, clock
        self.failures, self.opened_at, self._trial_out = 0, None, False
        self._lock = threading.Lock()

    @property
    def is_open(self):
        return self.opened_at is not None

    def allow(self) -> bool:
        with self._lock:
            if self.opened_at is None:
                return True
            if self.clock() - self.opened_at >= self.cooldown_s and not self._trial_out:
                self._trial_out = True  # half-open: exactly one trial request
                return True
            return False

    def record(self, ok: bool):
        with self._lock:
            was_open = self.opened_at is not None
            if ok:
                self.failures, self.opened_at, self._trial_out = 0, None, False
                if was_open and self.on_change:
                    self.on_change(False)
            else:
                self.failures += 1
                if was_open or self.failures >= self.threshold:
                    self.opened_at, self._trial_out = self.clock(), False
                    if self.on_change:
                        self.on_change(True)


class Budget:
    """Spend cap for the life of the process (resets on restart)."""

    def __init__(self, limit_usd: float):
        self.limit, self.spent = limit_usd, 0.0
        self._lock = threading.Lock()

    def can_spend(self, amount: float) -> bool:
        with self._lock:
            return self.spent + amount <= self.limit

    def add(self, amount: float):
        with self._lock:
            self.spent += amount

    def remaining(self) -> float:
        with self._lock:
            return max(self.limit - self.spent, 0.0)
