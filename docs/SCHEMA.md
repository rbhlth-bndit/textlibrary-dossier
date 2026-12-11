# Dossier schema

Strict by construction. The parser accepts a **subset of YAML** and rejects
everything else — multi-line scalars, anchors/aliases, flow mappings, tabs,
duplicate keys. A dossier that would need those is too clever for a versioned
artifact.

## Frontmatter

| Field | Type | Rule |
|---|---|---|
| `id` | string | `^[a-z0-9][a-z0-9-]{1,63}$`; also the filename stem |
| `title` | string | the claim of the document, not a topic |
| `class` | enum | `spec-section`, `release-notes`, `rfc`, `paper`, `readme` — sets the ceiling |
| `domain` | string | one word: `observability`, `security`, `evals`, … |
| `status` | enum | `draft`, `gold`, `superseded` |
| `source.url` | string | where the bytes came from |
| `source.kind` | enum | `spec`, `release`, `rfc`, `paper`, `repo`, `page` |
| `source.retrieved` | date | `YYYY-MM-DD`, when the snapshot was taken |
| `source.snapshot` | path | committed file, usually `sources/<id>.txt` |
| `source.sha256` | hex | sha256 of that file, lowercase, 64 chars |
| `date_range` | string | `YYYY-MM-DD..YYYY-MM-DD`, the source's own window |
| `commit_sha` | string \| null | for repository sources |
| `page_range` | string \| null | for paged sources, e.g. `14-22` |
| `supersedes` | id \| null | the dossier this one replaces |
| `depends_on` | list | dossier ids this one presupposes |
| `references` | list | external locators, each with a URL or a path |
| `gaps` | list | what this dossier cannot establish; `[]` is allowed, absence is not |
| `coverage` | map | **required for `release-notes`**: `{retained: n, total: m}`. `m` must equal the number of list entries counted in the snapshot |
| `anchors` | list | non-empty; see below |

## Anchors

```yaml
anchors:
  - id: a1
    claim: The specification defines no approval attribute for tool calls.
    quote: "gen_ai.tool.call.id — Unique identifier for the tool call."
    locator: sources/otel-genai-0-1-0.txt#L412-L414
```

- `id` is cited in the body as `[a1]`. An uncited anchor is an error: it means
  the evidence was collected and never used.
- `locator` must point into **this dossier's** `source.snapshot`. Cross-source
  anchoring is a second dossier, not a wider one.
- `quote` must appear verbatim inside the line range after whitespace
  normalisation. Paraphrase belongs in `claim`.
- `[UNVERIFIED]` is a reserved marker, not an anchor. Use it in prose when a
  sentence outruns the evidence.

## Supersession

A dossier never rewrites its predecessor. The chain is:

1. `stale_check.py --online` appends an observation to `ledger/proposals.jsonl`.
2. A human opens a PR that adds the new dossier and appends one line to
   `ledger/supersedes.jsonl`:
   ```json
   {"from":"otel-genai-0-1-0","to":"otel-genai-0-2-0","date":"2026-12-10","human":"rab","pr":"#24","reason":"0.2.0 removes the experimental attribute set"}
   ```
3. The new dossier sets `supersedes: otel-genai-0-1-0`; the old one moves to
   `status: superseded`.
4. `accept.py check` refuses either file if the ledger line is missing.

`supersedes` is a fact about a reviewed decision. No tool in this repository can
write it.

## Ceilings

`estimate_tokens = ceil(chars / 4)` over the whole file, frontmatter included.

| class | ceiling |
|---|---|
| `release-notes` | 800 |
| `readme` | 1,500 |
| `spec-section` | 2,200 |
| `rfc` | 2,500 |
| `paper` | 2,500 |

A flat 2,500 is wrong for both ends: a release note padded to 2,500 is noise,
and an RFC cut to 2,500 is a summary pretending to be a dossier.

## Coverage and the cost of evidence

Two dossiers, measured 2026-12-10:

| | spans (`spec-section`) | changelog (`release-notes`) |
|---|---|---|
| source | 49,205 chars · ~12,302 est | 23,432 chars · ~5,858 est |
| dossier | ~1,498 est | ~703 est |
| compression | 8.2× | 8.3× |
| anchors | 10 | 5 |
| cost per anchor | ~265 chars ≈ **66 est** | ~265 chars ≈ **66 est** |
| frontmatter share | 61% | 77% |
| entries covered | — (section) | **5 of 76 (6.6%)** |

The ratio is not a third law. Those two figures are observations of two sources that
each needed about one ceiling of evidence; `docs/COMPRESSION.md` adds a third class
that lands at 0.91×, and `tools/compression_law.py` fails if the corpus stops
supporting that reading.

Two laws follow, and they are the reason `coverage` exists.

1. **An anchor costs ~66 estimated tokens and does not shrink.** Evidence is
   priced per claim, not per byte. A dossier is roughly half evidence by weight.
2. **A ceiling is a coverage budget.** At 800 tokens, five anchors leave ~250
   words of prose — five facts about seventy-six entries.

A dossier that answers every question you wrote about it is not therefore
representative of its source. It is representative of the questions. Without a
denominator, "v0.1.0" reads as complete when it is 6% of the release.

So `release-notes` dossiers must declare `coverage: {retained, total}`, and
`accept.py` counts `total` from the snapshot rather than accepting it. The number
is not a quality score — 6% can be the right triage — it is the fact a reader
needs to decide whether to open the source.

## The 4/5 gate

Five questions written **before** the dossier is written, answerable from the
source but not from the title. A fresh agent receives the dossier only, answers,
and the answers file is scored:

```json
{
  "dossier": "example-good",
  "protocol": {"dossier_only": true, "web": false, "model": "…"},
  "questions": [
    {"prompt": "…", "expected": "…", "answer": "…", "correct": true}
  ]
}
```

Four of five is the floor. This is the only check that measures whether the
compression worked rather than whether it is well-formed.
