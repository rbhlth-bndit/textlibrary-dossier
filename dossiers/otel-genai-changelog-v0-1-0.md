---
id: otel-genai-changelog-v0-1-0
title: v0.1.0 splits one operation metric into one metric per operation
class: release-notes
domain: observability
status: gold
source:
  url: https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/d0e74ba6c48bcc4ded473b1828a8212f06b23753/CHANGELOG.md
  kind: release
  retrieved: 2026-12-10
  snapshot: sources/otel-genai-changelog-v0.1.0.md
  sha256: 303625da59c3e88dba51c5ffafea136e9c7b36f59d21c3d67205f9beea121728
date_range: 2026-11-21..2026-11-21
commit_sha: d0e74ba6c48bcc4ded473b1828a8212f06b23753
page_range: null
supersedes: null
depends_on: []
references:
  - https://github.com/open-telemetry/semantic-conventions-genai/releases/tag/v0.1.0
coverage:
  retained: 5
  total: 76
gaps:
  - Five of 76 entries are carried; the other 71 are not. This is a triage, not a changelog.
anchors:
  - id: a1
    claim: Inference operations left the shared operation-duration metric.
    quote: "Inference operations are no longer reported on `gen_ai.client.operation.duration`; use `gen_ai.client.inference.duration` instead."
    locator: sources/otel-genai-changelog-v0.1.0.md#L75-L84
  - id: a2
    claim: The per-message finish reason is deprecated for a response-level array.
    quote: "Deprecate `gen_ai.output.messages[].finish_reason` in favor of `gen_ai.response.finish_reasons`."
    locator: sources/otel-genai-changelog-v0.1.0.md#L136-L138
  - id: a3
    claim: A2A gained client and server span conventions.
    quote: "Add A2A protocol semantic conventions for client and server spans"
    locator: sources/otel-genai-changelog-v0.1.0.md#L148-L152
  - id: a4
    claim: Agent planning became its own operation.
    quote: "Add `plan` operation for GenAI agent planning/task decomposition spans."
    locator: sources/otel-genai-changelog-v0.1.0.md#L156-L157
  - id: a5
    claim: Usage attributes report billed counts when both are available.
    quote: "when a provider reports both billed and consumed token counts (for example, Cohere), `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens` SHOULD report the billed counts."
    locator: sources/otel-genai-changelog-v0.1.0.md#L311-L314
---

## What breaks

The single operation-duration metric stops carrying inference work, which moves
to its own histogram [a1]. A dashboard keyed on the old metric does not error; it
goes quiet, which is worse.

## What is added

A2A gains client and server spans [a3]. Planning becomes its own operation [a4].

## What changes meaning

The per-message finish reason is deprecated in favour of a response-level array
[a2]. Token usage means billed when a provider reports both [a5].

## Coverage

Five of 76 entries. The unrepresented 71 include most of the 20 breaking changes
and all 30 enhancements. This file is a triage, not a changelog.
