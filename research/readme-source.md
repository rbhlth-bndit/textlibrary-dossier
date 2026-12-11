# TextLibrary-Dossier

A dossier is a small, versioned Markdown file that compresses one source into
something a human and a coding agent can both read, where **every claim points at
a committed snapshot of the source**. Nothing in it is allowed to be unfalsifiable.

The unit of work is one dossier. The unit of trust is the anchor.

## Three commands

```bash
python tools/accept.py check dossiers/<id>.md     # structural gates
python tools/accept.py score dossiers/<id>.md answers.json   # the 4/5 gate
python tools/stale_check.py [--online]            # has any source moved?
python tools/accept.py selftest                   # prove every gate still bites
```

`check` is offline and deterministic. `stale_check` is offline unless you pass
`--online`, which is the only thing in this repository that touches the network.

## Layout

```
dossiers/           the artifacts (one file each)
sources/            committed snapshots, addressed by sha256
ledger/
  supersedes.jsonl  transitions between beliefs; append-only; human-signed
  proposals.jsonl   drift the watcher noticed; not a decision, an input
tools/
  dossier_lib.py    frontmatter parser, anchor resolver, size proxy
  accept.py         gates + the 4/5 scorer + selftest
  stale_check.py    source watcher
docs/SCHEMA.md      the contract, field by field
examples/           a worked good dossier and a bad one
```

## What is enforced, and what is merely declared

Enforced by `accept.py check`:

- frontmatter parses under a **strict YAML subset** (unknown syntax fails loudly)
- the declared `source.sha256` matches the snapshot on disk
- every anchor resolves to a line range **inside that snapshot**
- every anchor's `quote` appears verbatim inside its range
- every anchor is cited in the body as `[aN]`, and every citation exists
- no marketing terms from a short, explicit list
- the file stays under its **class ceiling** (see SCHEMA)
- a `supersedes:` edge has a ledger entry naming a human and a PR

Declared, not enforced:

- that the answering agent had no web access during `score`. The answers file
  must *declare* `protocol.web = false`; the script cannot see the network.
- that a human actually reviewed the PR a ledger entry names.

Those are harness promises. The repository records them so a reader can check
them, which is the most a file format can do.

## Size

`estimate_tokens = ceil(characters / 4)`, computed over the whole file. It is a
proxy, not a tokenizer — but it is the same proxy for everyone, so a ceiling
breach is a fact rather than an opinion. The dossier's own class sets the
ceiling; `spec-section` 2,200, `release-notes` 800, `rfc`/`paper` 2,500,
`readme` 1,500.

## Publishing

`tools/render_site.py` writes `index.html` at the repository root: one static page,
both dossiers, each with its coverage bar and its anchor table beside the prose.
No JavaScript, no external requests.

To publish: enable GitHub Pages on `main` / root. The page is the artifact; the
repository is the evidence.

### Attribution

The pinned sources are other people's work. `sources/otel-genai-spans-v0.1.0.md`
and `sources/otel-genai-changelog-v0.1.0.md` are from
`open-telemetry/semantic-conventions-genai` at commit `d0e74ba`, Apache-2.0.
Each dossier records the URL, retrieval date and sha256 of the snapshot it
quotes. The dossier text itself is the compiler's.

## Status

`draft` → `gold` when `score` returns 4/5 or better. `gold` → `superseded` only
through a merged PR that appends to `ledger/supersedes.jsonl`. No tool here can
promote a dossier; they can only refuse it.
