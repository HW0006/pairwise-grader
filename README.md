# pairwise-grader

An LLM judge that compares two responses to the same prompt and says which is better, using Claude Opus 5.5.

LLM judges tend to favor whichever answer they read first. To catch that, each pair is judged twice, once as A-then-B and once as B-then-A. If both rounds pick the same answer, it wins. If they disagree, the pair is scored a tie and marked inconsistent.

![How pairwise-grader works](images/how-it-works.png)

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
export ANTHROPIC_API_KEY=...   # or sign in with `ant auth login`
```

## Usage

Input is JSONL, one pair per line. `rubric` is optional:

```json
{"id": "capital", "prompt": "What is the capital of Australia?", "a": "Canberra.", "b": "Sydney."}
```

```bash
.venv/bin/python -m pairgrader examples/sample.jsonl --out results.jsonl
```

Options: `--effort low|medium|high|xhigh|max` (default `medium`), `--workers N` (default 4).

Output: each pair's winner (`A`, `B`, or `tie`), whether the two orderings agreed, and the judge's reasoning from both rounds go to `results.jsonl`. A summary prints at the end:

```
   capital  winner=A
      boil  winner=B
   reverse  winner=A
      tone  winner=B

A wins 2/4, B wins 2/4, ties 0/4
Position-consistent: 4/4
```

From Python:

```python
from pairgrader import compare, make_client
result = compare(make_client(), prompt, response_a, response_b)
print(result.winner, result.consistent)
```

## Tests

The tests use a fake client, so they make no API calls:

```bash
.venv/bin/python -m pytest -q
```
