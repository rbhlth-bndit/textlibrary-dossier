---
id: otel-genai-spans-v0-1-0
title: GenAI span conventions make prompt capture opt-in and fail closed
class: spec-section
domain: observability
status: gold
source:
  url: https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/d0e74ba6c48bcc4ded473b1828a8212f06b23753/docs/gen-ai/gen-ai-spans.md
  kind: spec
  retrieved: 2026-12-10
  snapshot: sources/otel-genai-spans-v0.1.0.md
  sha256: d5903bcc51af6458ac99ef213392a0674f223d6f237446dcff19545f256557a8
date_range: 2026-11-21..2026-11-21
commit_sha: d0e74ba6c48bcc4ded473b1828a8212f06b23753
page_range: null
supersedes: null
depends_on: []
references:
  - https://github.com/open-telemetry/semantic-conventions-genai/releases/tag/v0.1.0
gaps:
  - The file carries no internal dates; date_range is the release tag's date.
  - This document defines no approval, consent, or authorization attribute. Absence here is not absence in the attribute registry.
  - The spec states the default. Whether any SDK actually ships fail-closed is not established by this text.
anchors:
  - id: a1
    claim: Content is not captured by default; capture is an explicit opt-in.
    quote: "OpenTelemetry instrumentations SHOULD NOT capture them by default, but SHOULD provide an option for users to opt in."
    locator: sources/otel-genai-spans-v0.1.0.md#L477-L478
  - id: a2
    claim: The default configuration value records no content on either signal.
    quote: "Do not capture content on spans or events. (Default)"
    locator: sources/otel-genai-spans-v0.1.0.md#L562-L562
  - id: a3
    claim: An unrecognised configuration value falls back to no content.
    quote: "If an unrecognized or invalid value is provided, instrumentations SHOULD default to `NO_CONTENT`."
    locator: sources/otel-genai-spans-v0.1.0.md#L569-L569
  - id: a4
    claim: The environment variable name is fixed, not chosen by the implementer.
    quote: "If this configuration is provided via an environment variable, the environment variable MUST be named `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT`."
    locator: sources/otel-genai-spans-v0.1.0.md#L555-L556
  - id: a5
    claim: Schema-bearing attributes are excluded from the capture switch.
    quote: "Attributes providing schemas rather than user/model payload content"
    locator: sources/otel-genai-spans-v0.1.0.md#L547-L547
  - id: a6
    claim: An external upload hook runs even when the span is not sampled.
    quote: "If such a hook is supported and explicitly configured, instrumentations SHOULD invoke it regardless of the span sampling decision"
    locator: sources/otel-genai-spans-v0.1.0.md#L579-L580
  - id: a7
    claim: High-cardinality identifiers stay out of span names.
    quote: "The response identifier is high cardinality, so it is not included in the span name."
    locator: sources/otel-genai-spans-v0.1.0.md#L64-L66
  - id: a8
    claim: One span covers the logical operation including retries.
    quote: "If a transient issue happened and the request was retried automatically, the corresponding span SHOULD cover the duration of the logical operation with all retries."
    locator: sources/otel-genai-spans-v0.1.0.md#L34-L36
  - id: a9
    claim: The convention fixes the reference attributes but not where the bytes live.
    quote: "This convention does not prescribe the URI scheme, object layout, serialization format, retention policy, or access mechanism."
    locator: sources/otel-genai-spans-v0.1.0.md#L609-L611
  - id: a10
    claim: A fetch-response span is named for its operation, not its response identifier.
    quote: "**Span name** SHOULD be `{gen_ai.operation.name}`."
    locator: sources/otel-genai-spans-v0.1.0.md#L62-L66
---

## What this document decides

Prompt text, model output, and system instructions are treated as sensitive and
large, so the specification declines to collect them implicitly [a1]. The
configuration that turns capture on has four values, and its default records
nothing on either signal [a2]. An unrecognised value does not enable capture; it
falls back to `NO_CONTENT` [a3]. That is a fail-closed default in the only place
it matters — the moment an operator mistypes a variable.

That variable is not a local convention. If the setting arrives through the
environment it MUST be named `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT` [a4],
which means two instrumentations can be configured by the same deployment
without either of them inventing a name.

## What the switch covers

It governs payload content: input and output messages, system instructions,
tool-call arguments and results, retrieval query text, prompt variables, and
memory records. It does not govern attributes that carry schemas rather than
data [a5] — `gen_ai.tool.definitions` is the named example. The distinction is
usable: a dormant tool schema is not user content, and conflating the two either
over-redacts telemetry or leaks it.

## What the specification leaves to the implementer

Where the bytes live, and how long, is out of scope by construction: the
convention fixes the reference attributes but prescribes no URI scheme, object
layout, serialisation, retention policy, or access mechanism [a9]. An upload hook
that stores content elsewhere runs regardless of the sampling decision [a6],
which is deliberate — sampling decides what to *keep as telemetry*, not whether
to hand the payload to a configured sink.

Two span rules follow the same shape. A span covers the logical operation and
its retries rather than each attempt [a8]. Its name is the operation it performs
and nothing else [a10], so high-cardinality identifiers stay out [a7] and a
backend can group by operation without an unbounded name explosion.

## Reading

The document is a capture policy disguised as a telemetry convention. It decides
what is sensitive, defaults the answer to "don't", and names the switch — then
stops exactly where governance would begin. Nothing here records who approved a
capture decision, or that one was made at all. [UNVERIFIED]
