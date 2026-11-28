import pytest

from subnetrouter import Router


def exact(task, answer):
    return 1.0 if answer == task * 2 else 0.0


def good(task):
    return task * 2


def bad(task):
    return task * 2 + 1


def crash(task):
    raise RuntimeError("down")


def test_unknown_subnet_raises():
    with pytest.raises(KeyError):
        Router().choose("nope")


def test_router_converges_on_the_best_worker():
    r = Router(epsilon=0.1, seed=0)
    r.register("dbl", "good", good)
    r.register("dbl", "bad", bad)
    for i in range(200):
        r.run("dbl", i, exact)
    board = r.leaderboard("dbl")
    assert board[0][0] == "good"
    assert board[0][2] > 3 * board[1][2]
    assert board[0][1] > 0.9 and board[1][1] < 0.5


def test_crashing_worker_is_scored_zero_and_counted():
    r = Router(epsilon=0.0, seed=0)
    r.register("dbl", "crash", crash)
    name, answer, grade = r.run("dbl", 4, exact)
    assert (name, answer, grade) == ("crash", None, 0.0)
    assert r.stats[("dbl", "crash")].failures == 1
    assert r.stats[("dbl", "crash")].score < 0.5


def test_score_uses_exponential_moving_average():
    r = Router(alpha=0.5, epsilon=0.0)
    r.register("dbl", "good", good)
    r.run("dbl", 1, exact)
    assert r.stats[("dbl", "good")].score == pytest.approx(0.75)
    r.run("dbl", 1, exact)
    assert r.stats[("dbl", "good")].score == pytest.approx(0.875)


def test_exploration_samples_non_leaders():
    r = Router(epsilon=1.0, seed=5)
    r.register("dbl", "a", good)
    r.register("dbl", "b", good)
    picks = {r.choose("dbl") for _ in range(50)}
    assert picks == {"a", "b"}


def test_scorer_out_of_range_is_an_error():
    r = Router(epsilon=0.0)
    r.register("dbl", "good", good)
    with pytest.raises(ValueError):
        r.run("dbl", 1, lambda t, a: 2.0)


def test_recovering_worker_regains_traffic():
    state = {"ok": False}
    r = Router(alpha=0.3, epsilon=0.2, seed=1)
    r.register("dbl", "steady", lambda t: t * 2 if t % 4 else t * 2 + 1)  # ~75% right
    r.register("dbl", "late", lambda t: t * 2 if state["ok"] else t * 2 + 1)
    for i in range(100):
        r.run("dbl", i, exact)
    state["ok"] = True
    for i in range(300):
        r.run("dbl", i, exact)
    assert r.leaderboard("dbl")[0][0] == "late"
