---
id: example-bad
title: An example that must be refused, because its quote is not in the source
class: spec-section
domain: fixtures
status: draft
source:
  url: https://example.invalid/fixture-source.txt
  kind: spec
  retrieved: 2026-12-10
  snapshot: sources/example.txt
  sha256: cfb6795f0ae31fcf8036904dc7e1ccdff6bea517d77d3b2591cf0dc332f92a33
date_range: 2025-01-01..2025-01-03
supersedes: null
depends_on: []
references: []
gaps: []
anchors:
  - id: a1
    claim: The source says something it does not say.
    quote: "DELTA EPSILON ZETA"
    locator: sources/example.txt#L1-L1
---

## What it says

The source asserts `DELTA EPSILON ZETA` [a1], which is exactly the kind of
plausible sentence a model produces when it has stopped reading. [UNVERIFIED]
