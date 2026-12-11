# Examples

Both files point at `sources/example.txt`, a synthetic three-line source.

| file | `accept.py check` | why |
|---|---|---|
| `good.md` | exit 0 | quote found in range, both anchors cited, gaps recorded |
| `bad.md` | exit 1 | `ANCHOR_QUOTE` — the quoted text is not in the snapshot |

The bad one is the point. It is well-formed, plausible, correctly hashed, and
still refused, because the only thing that matters is whether the bytes are there.
