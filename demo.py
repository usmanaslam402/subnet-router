"""Three workers answer arithmetic tasks with different accuracy; the router learns who is best."""
import random

from subnetrouter import Router

rng = random.Random(1)


def make_worker(accuracy):
    def work(task):
        a, b = task
        return a + b if rng.random() < accuracy else a + b + rng.randint(1, 5)
    return work


def flaky(task):
    if rng.random() < 0.5:
        raise RuntimeError("timeout")
    return sum(task)


def scorer(task, answer):
    return 1.0 if answer == sum(task) else 0.0


router = Router(seed=3)
for name, fn in [("sharp", make_worker(0.95)), ("sloppy", make_worker(0.5)), ("flaky", flaky)]:
    router.register("add", name, fn)

for _ in range(300):
    router.run("add", (rng.randint(1, 99), rng.randint(1, 99)), scorer)

print(f"{'worker':8}{'score':>8}{'calls':>8}")
for name, score, calls in router.leaderboard("add"):
    print(f"{name:8}{score:8.2f}{calls:8d}")
