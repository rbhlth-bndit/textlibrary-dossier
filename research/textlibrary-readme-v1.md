---
id: textlibrary-readme-v1
title: A dossier is a versioned evidence set, and no tool in it may promote one
class: readme
domain: tooling
status: draft
source:
  url: https://github.com/rbhlth-bndit/textlibrary-dossier/blob/b9411d8bb22b813ff9e343d89e7e9994cac53420/README.md
  kind: repo
  retrieved: 2026-12-11
  snapshot: research/readme-source.md
  sha256: 6f8329300bfcee9fde7362431a9392fff889a24eda6c0e08d94a87b12c2aa221
date_range: 2026-12-11..2026-12-11
commit_sha: b9411d8bb22b813ff9e343d89e7e9994cac53420
page_range: null
supersedes: null
depends_on: []
references:
  - https://github.com/rbhlth-bndit/textlibrary-dossier
gaps:
  - The file carries no internal dates; date_range is the retrieval date.
  - The 4/5 gate is described but not run on this dossier; a compiler cannot be its own held-out answerer.
  - Whether the offline claim holds on a platform other than the one that built it is not established by this text.
anchors:
  - id: a1
    claim: A dossier compresses one source and carries a pointer for every claim.
    quote: "compresses one source into something a human and a coding agent can both read"
    locator: research/readme-source.md#L3-L5
  - id: a2
    claim: The unit of work is the dossier and the unit of trust is the anchor.
    quote: "The unit of work is one dossier. The unit of trust is the anchor."
    locator: research/readme-source.md#L7-L7
  - id: a3
    claim: Only the optional online stale check touches the network; the gates do not.
    quote: "`check` is offline and deterministic. `stale_check` is offline unless you pass `--online`, which is the only thing in this repository that touches the network."
    locator: research/readme-source.md#L18-L19
  - id: a4
    claim: The no-web condition of the score run is declared by the answers file, not observed by the tool.
    quote: "that the answering agent had no web access during `score`. The answers file must *declare* `protocol.web = false`; the script cannot see the network."
    locator: research/readme-source.md#L52-L53
  - id: a5
    claim: Size is a shared proxy, adopted so that a ceiling breach is arithmetic.
    quote: "It is a proxy, not a tokenizer — but it is the same proxy for everyone, so a ceiling breach is a fact rather than an opinion."
    locator: research/readme-source.md#L61-L63
  - id: a6
    claim: Status moves only through a scored run and a merged, human-signed edge; tools can refuse but not promote.
    quote: "No tool here can promote a dossier; they can only refuse it."
    locator: research/readme-source.md#L86-L88
---

## What a dossier is

One source, one file, one pointer per claim [a1]. The repository does not offer a
second kind of artifact: the unit of work is the dossier, and the unit of trust is
the anchor, so two dossiers are compared by what they cite rather than by how they
read [a2].

## What is checked, and what is promised

The structural gates are offline and deterministic. The only step that contacts the
network is the optional stale check, and it is opt-in [a3]. That boundary is the
reason a gate result can be reproduced from the repository alone.

One condition is declared instead: the answering agent's lack of web access during
the held-out run. The answers file must declare `protocol.web = false`, and the
script cannot see the network [a4]. Saying so is the honest form of a guarantee the
format cannot enforce.

## Size is a proxy, deliberately

Ceilings are measured with a fixed four-characters-per-token proxy, chosen so that
two people and two machines compute the same number — a breach is arithmetic, not an
argument [a5]. The proxy is coarse by design; a finer tokenizer would move the
numbers and not the dispute.

## Status cannot be self-assigned

`gold` requires a scored run at 4/5 or better, and `superseded` requires a merged PR
that appends to the ledger. Nothing in the tooling promotes a dossier; the tools can
only refuse one [a6].
