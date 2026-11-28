"""Route tasks across competing workers using validator-style scoring.

Each task type ("subnet") has several workers. After a worker answers, a scorer grades
the answer from 0 to 1. The router keeps an exponential moving average of each worker's
score and picks the best one most of the time, while still sampling others at a small
rate (epsilon-greedy) so a worker that improves can be noticed.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class WorkerStats:
    score: float = 0.5          # prior: unknown workers start in the middle
    calls: int = 0
    failures: int = 0


@dataclass
class Router:
    alpha: float = 0.2          # weight of the newest score in the moving average
    epsilon: float = 0.1        # share of calls used to explore
    seed: int | None = None
    workers: dict[str, dict[str, Callable]] = field(default_factory=dict)
    stats: dict[tuple[str, str], WorkerStats] = field(default_factory=dict)

    def __post_init__(self):
        self._rng = random.Random(self.seed)

    def register(self, subnet: str, name: str, fn: Callable) -> None:
        self.workers.setdefault(subnet, {})[name] = fn
        self.stats.setdefault((subnet, name), WorkerStats())

    def choose(self, subnet: str) -> str:
        names = list(self.workers.get(subnet, {}))
        if not names:
            raise KeyError(f"no workers registered for subnet '{subnet}'")
        if len(names) > 1 and self._rng.random() < self.epsilon:
            return self._rng.choice(names)
        return max(names, key=lambda n: self.stats[(subnet, n)].score)

    def run(self, subnet: str, task, scorer: Callable):
        """Send a task to one worker, grade the answer, update its score."""
        name = self.choose(subnet)
        st = self.stats[(subnet, name)]
        st.calls += 1
        try:
            answer = self.workers[subnet][name](task)
            grade = float(scorer(task, answer))
            if not 0.0 <= grade <= 1.0:
                raise ValueError("scorer must return a value between 0 and 1")
        except ValueError:
            raise
        except Exception:
            st.failures += 1
            grade, answer = 0.0, None
        st.score = (1 - self.alpha) * st.score + self.alpha * grade
        return name, answer, grade

    def leaderboard(self, subnet: str) -> list[tuple[str, float, int]]:
        rows = [(n, s.score, s.calls) for (sn, n), s in self.stats.items() if sn == subnet]
        return sorted(rows, key=lambda r: -r[1])
