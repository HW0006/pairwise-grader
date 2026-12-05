"""Offline tests: a fake client stands in for Claude, so no API calls are made."""

from types import SimpleNamespace

from pairgrader import Judgment, compare


class FakeClient:
    """Returns scripted judgments in order and records each request."""

    def __init__(self, winners):
        self._winners = list(winners)
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))

    def _parse(self, **kwargs):
        self.requests.append(kwargs)
        w = self._winners.pop(0)
        return SimpleNamespace(stop_reason="end_turn", parsed_output=Judgment(reasoning="r", winner=w))


def test_consistent_pick_for_a():
    # Original order: A is first -> "first". Swapped: A is second -> "second".
    result = compare(FakeClient(["first", "second"]), "p", "good", "bad")
    assert result.winner == "A" and result.consistent


def test_consistent_pick_for_b():
    result = compare(FakeClient(["second", "first"]), "p", "bad", "good")
    assert result.winner == "B" and result.consistent


def test_position_bias_becomes_tie():
    # Judge always picks whichever came first: that's position bias, not a preference.
    result = compare(FakeClient(["first", "first"]), "p", "x", "y")
    assert result.winner == "tie" and not result.consistent


def test_both_tie_is_consistent():
    result = compare(FakeClient(["tie", "tie"]), "p", "x", "y")
    assert result.winner == "tie" and result.consistent


def test_second_call_swaps_order():
    client = FakeClient(["first", "second"])
    compare(client, "p", "AAA", "BBB")
    first_msg = client.requests[0]["messages"][0]["content"]
    second_msg = client.requests[1]["messages"][0]["content"]
    assert first_msg.index("AAA") < first_msg.index("BBB")
    assert second_msg.index("BBB") < second_msg.index("AAA")
