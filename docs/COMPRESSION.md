# Does 8.2x generalise?

`docs/SCHEMA.md` records that two dossiers compressed their sources by 8.2x and
8.3x. Two points are an observation. This document is the test of whether they are a
law, and the answer is no: the ratio is not a property of the format. It is the
source's size divided by the evidence the class ceiling pays for, and below the wall
a dossier can come out *larger* than the source it compresses.

Ticket: AE-0003. Measured 2026-12-11 against the corpus at `agent/ae-0003`.

## What was claimed

From `docs/SCHEMA.md` (measured 2026-12-10):

| | spans (`spec-section`) | changelog (`release-notes`) |
|---|---|---|
| source | 49,205 chars · ~12,302 est | 23,432 chars · ~5,858 est |
| dossier | ~1,498 est | ~703 est |
| compression | 8.2x | 8.3x |

Two figures, one method, two classes. The question is whether a third class lands
near 8.2x, which would make the ratio a format law, or somewhere else, which would
make it a coincidence of two sources that each happened to need about one class
ceiling's worth of evidence.

## Pre-registered test

Before the third dossier was compiled, the corpus supported two readings:

- **C (constant).** A dossier is about one eighth of its source, whatever the
  source. Under C, a source of 894 est yields a dossier of ~109 est, which is ~436
  characters, which is ~73 characters per anchor for a six-anchor dossier.
- **B (budget).** A dossier is the evidence it needs, bounded above by its class
  ceiling: `dossier_est = min(evidence_need, fill x ceiling)`, so
  `ratio = source_est / min(evidence_need, fill x ceiling)`.

C is already in trouble by arithmetic on the two existing dossiers, which spend 562
and 599 characters per anchor. At 73 characters per anchor an anchor could not carry
a quote, a locator, a claim and its frontmatter share. The decisive measurement was
therefore a source *smaller than its class ceiling*, where C must produce a dossier
below the price of its own evidence while B must produce something near one anchor
set. This is the case the earlier run deferred, because guessing at it would have
contaminated the set.

## Corpus

<!-- measure:begin -->
| dossier | class | source est | dossier est | ratio | ceiling fill | anchors | chars/anchor |
|---|---|---|---|---|---|---|---|
| rfc9457-problem-details | rfc | 8,526 | 776 | 10.99× | 0.310 | 5 | 621 |
| otel-genai-changelog-v0-1-0 | release-notes | 5,858 | 703 | 8.33× | 0.879 | 5 | 562 |
| otel-genai-spans-v0-1-0 | spec-section | 12,302 | 1,498 | 8.21× | 0.681 | 10 | 599 |
| textlibrary-readme-v1 | readme | 894 | 984 | 0.91× | 0.656 | 6 | 656 |
<!-- measure:end -->

`ratio = source est / dossier est`; `ceiling fill = dossier est / class ceiling`.
The three rows are every dossier in the repository: two catalog entries under
`dossiers/`, one study artifact under `research/` (class `readme`, source = this
repository's own `README.md`, pinned byte-for-byte at `research/readme-source.md`).

The third class was chosen because it is the case that decides the question: 894 est
against a 1,500 est ceiling. It is a draft and lives outside `dossiers/` on purpose -
a study artifact should not join the catalog, and its 4/5 gate was not run because
the compiler cannot be its own held-out answerer.

## What the third class says

The readme dossier came out at 984 est against an 894-est source: **ratio 0.91x**.
It is larger than its source. The dossier is not padded - its body costs 228
characters per anchor against the spans dossier's 231, and its total is the highest
in the corpus only because six anchors' worth of frontmatter is spread over a short
source. It is simply what six anchored claims cost when the source is small enough
that the ceiling never binds.

That kills C as stated and keeps B. The mechanism is visible in the fill column: the
two above-the-wall dossiers fill 0.681 and 0.879 of their ceilings, while the
sub-ceiling source fills 0.656 of a ceiling it was never forced to reach. The ratio
in the first two rows is therefore `source / (fill x ceiling)`, which is an identity,
not a law:

- `12,302 / (0.681 x 2,200) = 8.21`
- `5,858 / (0.879 x 800) = 8.33`

Any two sources that need about one ceiling of evidence and sit at similar multiples
of that ceiling will produce similar ratios. The similarity is real; the constancy is
not.

## What survives

1. **Evidence has a price.** Every anchor here costs 562-656 characters including
   its frontmatter share. A dossier cannot be shrunk below its anchor set, and the
   tool now fails if a dossier drops under 300 characters per anchor.
2. **A ceiling is a coverage budget.** Confirmed again: the dossier's size is
   explained by anchors x price, and the ceiling only decides when the compiler must
   stop, not how much smaller than the source it gets to be.
3. **`min(source, budget)` is the shape.** Below the wall the dossier tracks its
   evidence; above the wall it tracks the ceiling. "Compression" is the wrong word
   for the first regime - the output is a restatement with pointers, and it can be
   longer.

## What would have supported the constant

A fourth class whose source is far above its ceiling at the same fill, or the same
source compiled twice by different models landing at the same ratio. The corpus has
neither. A single model compiled all three dossiers, so the fill values are one
compiler's habits, not a distribution, and `fill` is measured, not predicted.

## Limits

- n = 3, one source per class. This bounds a claim, it does not estimate a
  population.
- One compiler. The third dossier was written by the same model family that wrote
  the first two, so anchor density is a shared habit.
- `estimate_tokens` is `ceil(chars / 4)`. A real tokenizer would move every number
  and none of the ordering.
- The third source is this repository's own README. That is irrelevant to a size
  ratio and would be disqualifying for a knowledge test, which is why the 4/5 gate
  was not run.
- The pre-registration is post hoc in form: the dossier, this memo and the check
  were committed together, so git cannot prove which came first. The offsetting
  evidence is that the refutation is arithmetic - 73 characters per anchor is below
  any anchor this repository has ever cost - and does not depend on the value that
  was measured.
- The README is the pinned source. Editing it would invalidate
  `research/readme-source.md`; the recommendation that follows - a source smaller
  than its class ceiling is not compressed by a dossier of usual anchor density - is
  left to a human for that reason.

## Reproduce

```bash
python tools/compression_law.py            # the table, from the committed files
python tools/compression_law.py --check    # the falsifiers; exit 1 if the corpus moves
python tools/accept.py check research/textlibrary-readme-v1.md
```

`--check` fails when the historical ratios drift, when no sub-ceiling third class
exists, when every dossier sits near 8.2x, when an anchor gets cheaper than 300
characters, or when the table above stops matching the corpus.
