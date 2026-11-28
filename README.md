# subnet-router

A task router for networks where many independent workers compete to answer the same kind of request, as in decentralized AI networks. Each task type has a pool of workers. The router sends each task to one worker, a scorer grades the answer, and the grade feeds back into who gets the next task.

## How it decides

Every worker has a score between 0 and 1, an exponential moving average of its recent grades. New workers start at 0.5. Most tasks go to the highest-scoring worker. A small share (10% by default) goes to a random worker so that a worker that has improved, or a new one, still gets noticed. A worker that raises an error gets a grade of 0 and its failure is counted.

The moving average weights recent results more than old ones, so a worker that degrades loses traffic quickly, and one that recovers can earn it back. One of the tests checks the recovery case.

## Try it

```
python3 demo.py
```

The demo has three workers answering addition tasks, one accurate, one often wrong and one that crashes half the time. After 300 tasks the leaderboard shows the accurate worker with most of the calls.

## Use it

```python
from subnetrouter import Router

router = Router(alpha=0.2, epsilon=0.1)
router.register("summarize", "model-a", call_model_a)
router.register("summarize", "model-b", call_model_b)
name, answer, grade = router.run("summarize", text, my_scorer)
```

The scorer is yours to write. It takes the task and the answer and returns a number from 0 to 1. This is the hard part of a real network, since grading open-ended output takes either a reference answer or another model.

## Tests

```
pip install pytest
pytest
```

## License

MIT
