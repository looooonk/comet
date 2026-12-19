# COMET presentation figures

These are the four L4 graphics from slides 10–13. Each condition covers the
same 50 AppWorld tasks run three times. “Either try” counts a success if
either of up to two attempts passed offline evaluation within the shared
time budget. Failures and interruptions stay in the denominator.

## AgentKV at 50% retention

![Rebuilding after four calls yielded 29 successes and dynamic recovery yielded 31, compared with 16 without recovery and 36 with full cache.](headline.png)

## Recovery after two or four tool calls

![AgentKV at half retention recorded the largest difference, with 45 successes after two calls and 29 after four.](fixed.png)

## Success by KV retention

![First-attempt and either-attempt success for StreamingLLM, R-KV and AgentKV across four retention levels and four recovery policies.](retention.png)

## Time budget with recovery after two calls

![AgentKV at 50% retention went from 45 to 69 successes, and StreamingLLM at 90% went from 3 to 31.](budget.png)

The 1,800-second counts match [the paper results reported on main](https://github.com/looooonk/comet/blob/a5d19d3d8f665dccf6886e32a4ea9c66caa917c5/README.md#raising-the-budget-l4-1800-seconds).
The original slide supplied those counts before the team published the summary.
The raw follow-up records were unavailable. AgentKV also changed hosts from
Vast.ai to Google Cloud, so its gain cannot be attributed to time alone.

## Rebuild the figures

Run `python scripts/plot_presentation.py` from the repository root with
Matplotlib 3.10.8 installed. The [script](../../../../../scripts/plot_presentation.py)
uses Arial when available and writes the four PNGs here. No GPU is needed.

The [team grid](../../l4-g2-test50/team-grid.csv) provides the 36 original
120-second conditions. Its `fixed` policy triggers after four calls.
[Additional counts](additional-counts.csv) includes the
[full-cache control](https://github.com/looooonk/comet/blob/bff40aebc704310d9a19fc97c84e2cbcd9b9c532/documents/records/qwen9b/l4-fleet-full-control-status-2026-12-08.json),
the separate two-call runs for
[StreamingLLM](https://github.com/looooonk/comet/blob/614fa7280dee80cec30be1752ddc994c0acc0ede/documents/records/qwen9b/l4-fixed2-gcp-sl-results-2026-12-09.json),
[R-KV](https://github.com/looooonk/comet/blob/614fa7280dee80cec30be1752ddc994c0acc0ede/documents/records/qwen9b/l4-fixed2-modal-rkv-results-2026-12-09.json)
and [AgentKV](https://github.com/looooonk/comet/blob/614fa7280dee80cec30be1752ddc994c0acc0ede/documents/records/qwen9b/l4-fixed2-vast-akv-results-2026-12-10.json),
and the two longer-budget totals. Blank first-attempt counts are unavailable.
Hosts and interruption rates varied across the runs.
