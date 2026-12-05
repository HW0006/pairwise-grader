"""Pairwise LLM grader: ask Claude which of two responses is better.

Each pair is judged twice, once as (A, B) and once swapped as (B, A).
If both judgments pick the same response, that is the verdict. If they
disagree, the judge was swayed by position, so the pair is scored a tie
and marked inconsistent.
"""

from __future__ import annotations

from typing import Literal

import anthropic
from pydantic import BaseModel

MODEL = "claude-opus-5-5"

DEFAULT_RUBRIC = (
    "Which response better answers the user's prompt? Judge correctness first, "
    "then helpfulness and completeness, then clarity. Do not reward length for "
    "its own sake. Say 'tie' only if neither is meaningfully better."
)

SYSTEM = (
    "You are an impartial judge comparing two responses to the same prompt. "
    "The order the responses appear in is random and means nothing. "
    "Explain your reasoning briefly, then give your verdict."
)


class Judgment(BaseModel):
    reasoning: str
    winner: Literal["first", "second", "tie"]


class PairResult(BaseModel):
    id: str
    winner: Literal["A", "B", "tie"]
    consistent: bool  # both orderings agreed
    judgments: list[Judgment]  # [original order, swapped order]


def _judge_once(client, prompt: str, first: str, second: str, rubric: str, effort: str) -> Judgment:
    user = (
        f"<rubric>\n{rubric}\n</rubric>\n\n"
        f"<prompt>\n{prompt}\n</prompt>\n\n"
        f"<response_first>\n{first}\n</response_first>\n\n"
        f"<response_second>\n{second}\n</response_second>"
    )
    response = client.beta.messages.parse(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        messages=[{"role": "user", "content": user}],
        output_format=Judgment,
        output_config={"effort": effort},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"Judge refused: {response.stop_details}")
    return response.parsed_output


def compare(
    client,
    prompt: str,
    response_a: str,
    response_b: str,
    rubric: str = DEFAULT_RUBRIC,
    effort: str = "medium",
    id: str = "",
) -> PairResult:
    original = _judge_once(client, prompt, response_a, response_b, rubric, effort)
    swapped = _judge_once(client, prompt, response_b, response_a, rubric, effort)

    pick_original = {"first": "A", "second": "B", "tie": "tie"}[original.winner]
    pick_swapped = {"first": "B", "second": "A", "tie": "tie"}[swapped.winner]

    consistent = pick_original == pick_swapped
    winner = pick_original if consistent else "tie"
    return PairResult(id=id, winner=winner, consistent=consistent, judgments=[original, swapped])


def make_client() -> anthropic.Anthropic:
    return anthropic.Anthropic()
