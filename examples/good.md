---
id: example-good
title: The fixture source asserts a three-line fact and nothing else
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
commit_sha: null
page_range: null
supersedes: null
depends_on: []
references: []
gaps:
  - The fixture is synthetic, so it establishes nothing about a real specification.
anchors:
  - id: a1
    claim: The source opens with a three-token assertion.
    quote: "ALPHA BETA GAMMA"
    locator: sources/example.txt#L1-L1
  - id: a2
    claim: The second line names itself as the fixture source.
    quote: "second line of the fixture source"
    locator: sources/example.txt#L2-L2
---

## What it says

The fixture makes one assertion, `ALPHA BETA GAMMA` [a1], and then identifies
itself as a fixture [a2]. There is no third claim to extract, and inventing one
would be the failure this format exists to prevent.

## What it does not say

Nothing about date range, ownership, or versioning appears in the bytes. The
frontmatter's `date_range` is therefore an assertion by the compiler, not a
reading of the source. [UNVERIFIED]
