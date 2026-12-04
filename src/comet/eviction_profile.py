"""What an attempt's saved retention events say about the entries it held.

Reads retention events and token counts only; it never reads outcomes or evaluator output.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from comet.engine.contracts import REFERENCE_COMPACT_INTERVAL


def target_of(entry_budget: int | None, retention: float | None) -> Callable[[int], int]:
    """Entries kept at a transcript length: an absolute budget, or a share of the transcript."""
    if entry_budget:
        return lambda logical: min(logical, entry_budget)
    if retention is None:
        raise ValueError("An attempt without an entry budget needs its retention")
    return lambda logical: math.ceil(logical * retention)


def held_share(events: list[dict], logical_tokens: int) -> float | None:
    """Token-averaged share of the full cache attended to, for an attempt with no rebuild.

    The forward of token p attends to the entries kept by the last selection before it plus
    the tokens since, where a full cache holds p. Events must be every selection in order.
    """
    if logical_tokens <= 0:
        return None
    total, position, held = 0.0, 0, 0
    for event in events:
        stop = event["logical_cached_tokens"]
        if not position <= stop <= logical_tokens:
            raise ValueError("Retention events are out of order or beyond the transcript")
        total += sum((held + step) / (position + step) for step in range(1, stop - position + 1))
        if held + stop - position != event["physical_before"]:
            # A rebuild refills the cache, so its attempt is not one continuous profile.
            raise ValueError("Retention events do not describe one continuous cache")
        position, held = stop, event["target_tokens"]
    total += sum((held + step) / (position + step) for step in range(1, logical_tokens - position + 1))
    return total / logical_tokens


def generation_calls(
    raw_token_ids: list[int],
    contexts: list[int],
    *,
    end_token: int,
    max_new_tokens: int,
    max_context_tokens: int,
) -> list[dict]:
    """Prefilled and generated token counts of each call of a saved attempt with no rebuild.

    `contexts` are the transcript lengths the runner recorded before each call generated, the
    `context_tokens` of its recovery events. A call generates from there to its end-of-turn
    token, its token limit or the end of the saved transcript. Only the last call may have
    failed while its block was read, which leaves its context beyond the transcript.
    """
    calls, position, saved = [], 0, len(raw_token_ids)
    for index, context in enumerate(contexts):
        if context < position or (context > saved and index < len(contexts) - 1):
            raise ValueError("Recorded contexts do not follow the saved transcript")
        if context > saved:
            calls.append({"prompt_tokens": saved - position, "generated_tokens": 0})
            break
        limit = min(max_new_tokens, max_context_tokens - context, saved - context)
        generated = next(
            (count + 1 for count in range(limit) if raw_token_ids[context + count] == end_token),
            limit,
        )
        calls.append({"prompt_tokens": context - position, "generated_tokens": generated})
        position = context + generated
    return calls


def reference_selections(calls: list[dict], target: Callable[[int], int]) -> list[tuple[int, dict]]:
    """Every selection the reference schedule makes over these generation calls, with its call.

    A call is its prefilled and generated token counts. Nothing is selected while a call's
    prompt is read. When a call's count reaches the interval, the selection runs over the cache
    before that token is forwarded, and only if the cache exceeds its target.
    """
    selections, logical, held = [], 0, 0
    for index, call in enumerate(calls, 1):
        logical += call["prompt_tokens"]
        held += call["prompt_tokens"]
        for count in range(1, call["generated_tokens"] + 1):
            if count % REFERENCE_COMPACT_INTERVAL == 0 and held > (keep := target(logical)):
                event = {
                    "logical_cached_tokens": logical,
                    "physical_before": held,
                    "target_tokens": keep,
                    "turn_generated_tokens": count,
                }
                selections.append((index, event))
                held = keep
            logical += 1
            held += 1
    return selections


def reference_profile(
    calls: list[dict], events: list[dict], target: Callable[[int], int], *, failed: bool = False
) -> dict:
    """Summarize the trigger of an attempt whose recorded selections are exactly the expected ones.

    A failed last call may have stopped on an interval token before its selection ran.
    """
    accepted = [reference_selections(calls, target)]
    if failed and calls and calls[-1]["generated_tokens"]:
        last = {**calls[-1], "generated_tokens": calls[-1]["generated_tokens"] - 1}
        accepted.append(reference_selections([*calls[:-1], last], target))
    matched = next((fired for fired in accepted if [e for _, e in fired] == events), None)
    if matched is None:
        raise ValueError("Recorded selections are not those the reference schedule makes")
    interval = REFERENCE_COMPACT_INTERVAL
    return {
        "calls": len(calls),
        "calls_reaching_interval": sum(call["generated_tokens"] >= interval for call in calls),
        "firings": sum(call["generated_tokens"] // interval for call in calls),
        "selections": len(matched),
        "first_selection_call": matched[0][0] if matched else None,
    }


def export_fields(attempt: dict, trajectory: dict, retention: float | None = None) -> dict:
    """What a compact export carries about the entries one saved attempt held."""
    events = trajectory.get("retention_events", [])
    fields = {"compactions": len(events), "held_share": None}
    if not attempt.get("rebuilds"):
        fields["held_share"] = held_share(events, len(trajectory.get("raw_token_ids", [])))
    if attempt.get("eviction_schedule") == "reference":
        calls = trajectory["generation_calls"]
        target = target_of(attempt.get("entry_budget"), retention)
        failed = bool(attempt.get("generation_failures"))
        fields["generation_calls"] = calls
        fields["reference_profile"] = reference_profile(calls, events, target, failed=failed)
    return fields
