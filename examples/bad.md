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
  sha256: df89f1cb5f07df19b89d7ca5405c15242571de9e6f162293a7b5e0e1ee28340e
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
