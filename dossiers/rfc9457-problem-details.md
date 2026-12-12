---
id: rfc9457-problem-details
title: RFC 9457 makes an error's type a URI, and makes unknown members safe
class: rfc
domain: protocols
status: draft
source:
  url: https://www.rfc-editor.org/rfc/rfc9457.txt
  kind: rfc
  retrieved: 2026-12-11
  snapshot: sources/rfc9457.txt
  sha256: f2b3db92fb0bf3489cb3841a0da0c0d88dff40797b64d40b6123085183886c7b
date_range: 2023-07-01..2023-07-31
commit_sha: null
page_range: null
supersedes: null
depends_on: []
references:
  - https://www.rfc-editor.org/rfc/rfc9457.txt
gaps:
  - The snapshot states the publication month, not the day; date_range is the month.
  - Whether any given implementation honours the MUST on status is not established by the text.
anchors:
  - id: a1
    claim: This document replaces RFC 7807.
    quote: "This document obsoletes RFC 7807."
    locator: sources/rfc9457.txt#L21-L21
  - id: a2
    claim: The JSON form has its own media type, not application/json.
    quote: 'it uses the "application/problem+json"'
    locator: sources/rfc9457.txt#L114-L114
  - id: a3
    claim: An absent type is not an absent identity; it defaults to about:blank.
    quote: 'When this member is not present, its value is assumed to be "about:blank".'
    locator: sources/rfc9457.txt#L254-L255
  - id: a4
    claim: A member with the wrong value type is ignored, not rejected.
    quote: "If a member's value type does not match the specified type, the member MUST be ignored -- i.e., processing will continue as if the member had not been present."
    locator: sources/rfc9457.txt#L242-L245
  - id: a5
    claim: The status member is advisory, while the real HTTP status must agree.
    quote: 'The "status" member, if present, is only advisory; it conveys the HTTP status code used for the convenience of the consumer.'
    locator: sources/rfc9457.txt#L298-L299
---

## What it decides

An error is identified by a URI, not by a string. The `type` member is the
problem's primary identifier, and when it is missing the identifier is still
defined: `about:blank` [a3]. That is a deliberate choice to make "no type" a
value rather than a gap.

The wire form has its own media type, `application/problem+json` [a2], so a
generic JSON parser is not the contract — the media type is.

## The two rules that make it safe to extend

A member whose value type does not match is ignored, and processing continues
[a4]. That single sentence is what lets producers add extension members without
breaking old consumers, and it is why the format survived from RFC 7807 [a1]
without a version negotiation scheme.

The second rule is about honesty in the response: `status` is advisory, but a
generator MUST use the same status code in the actual HTTP response [a5]. The
body may repeat the code; the transport carries the truth.

## Reading

This is a registry-shaped format wearing a JSON body. The identity lives in a
URI that consumers MUST treat as primary, the body is allowed to be partially
understood, and the transport status outranks the copy inside the document. Three
ordinary decisions, each one making the format harder to misuse than to use.
