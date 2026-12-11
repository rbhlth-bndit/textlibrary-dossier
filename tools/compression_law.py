"""Test whether a compression ratio generalises, and refuse to certify it otherwise.

  compression_law.py                measure every dossier and print the table
  compression_law.py --check        assert the corpus still supports the finding
  compression_law.py --write-memo   rewrite the measured block in docs/COMPRESSION.md

The claim under test is the one docs/SCHEMA.md records: two dossiers compressed
their sources by 8.2x and 8.3x. Two points do not make a law. This tool measures
every dossier in the repository - including classes added after the claim was
written - and fails when the corpus no longer supports the reading in
docs/COMPRESSION.md.

The distinction it enforces: a ratio is an observation, a ratio rule is a law. The
check passes only while a third class exists, sits below its own class ceiling, and
lands far enough from 8.2x that the constant cannot be the explanation.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dossier_lib import (  # noqa: E402
    CLASS_CEILINGS,
    DEFAULT_CEILING,
    DossierError,
    estimate_tokens,
    parse_dossier,
    sha256_file,
)

ROOT = Path(__file__).resolve().parents[1]
MEMO = ROOT / "docs" / "COMPRESSION.md"
SCOPES = ("dossiers", "research")
MEMO_BEGIN = "<!-- measure:begin -->"
MEMO_END = "<!-- measure:end -->"

# The two points the claim was made from, and the ratio each one recorded.
HISTORIC = {
    "otel-genai-spans-v0-1-0": 8.21,
    "otel-genai-changelog-v0-1-0": 8.33,
}
HISTORIC_TOLERANCE = 0.05

# A third class must exist, and one of its sources must be small enough that the
# dossier is not forced to fill the ceiling - the case that separates a compression
# constant from a ceiling budget.
MIN_CLASSES = 3

# The constant dies when some dossier in the corpus sits this far below it.
CONSTANT_RATIO = 8.2
FALSIFIED_AT_OR_BELOW = 4.0

# Evidence has a price: every anchor carries a quote, a locator and a claim, so a
# dossier cannot be arbitrarily small for a given number of anchors. The floor is
# per dossier, not per class, and is what refuses an 8.2x claim on a short source.
MIN_CHARS_PER_ANCHOR = 300.0


@dataclass
class Row:
    id: str
    cls: str
    ceiling: int
    source_est: int
    dossier_est: int
    anchors: int
    chars: int
    hash_ok: bool

    @property
    def ratio(self) -> float:
        return self.source_est / self.dossier_est

    @property
    def fill(self) -> float:
        return self.dossier_est / self.ceiling

    @property
    def chars_per_anchor(self) -> float:
        return self.chars / self.anchors


def measure() -> list[Row]:
    rows: list[Row] = []
    for scope in SCOPES:
        for path in sorted((ROOT / scope).glob("*.md")):
            try:
                fm, _ = parse_dossier(path)
            except DossierError:
                continue
            klass = fm.get("class")
            source = fm.get("source")
            if not klass or not isinstance(source, dict):
                continue
            snapshot = ROOT / str(source.get("snapshot") or "")
            if not snapshot.is_file():
                raise SystemExit(f"FAIL  SNAPSHOT  {path.name}: snapshot {snapshot} is missing")
            declared = str(source.get("sha256") or "").lower()
            text = path.read_text(encoding="utf-8")
            anch = fm.get("anchors") or []
            rows.append(Row(
                id=str(fm.get("id") or path.stem),
                cls=str(klass),
                ceiling=CLASS_CEILINGS.get(str(klass), DEFAULT_CEILING),
                source_est=estimate_tokens(snapshot.read_text(encoding="utf-8")),
                dossier_est=estimate_tokens(text),
                anchors=len(anch),
                chars=len(text),
                hash_ok=sha256_file(snapshot) == declared,
            ))
    rows.sort(key=lambda r: (-r.ratio, r.id))
    return rows


def table(rows: list[Row]) -> str:
    out = [
        "| dossier | class | source est | dossier est | ratio | ceiling fill | anchors | chars/anchor |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        out.append(
            f"| {r.id} | {r.cls} | {r.source_est:,} | {r.dossier_est:,} | {r.ratio:.2f}× "
            f"| {r.fill:.3f} | {r.anchors} | {r.chars_per_anchor:.0f} |"
        )
    return "\n".join(out)


def check_block(rows: list[Row]) -> list[tuple[bool, str, str]]:
    results: list[tuple[bool, str, str]] = []

    bad_hashes = [r.id for r in rows if not r.hash_ok]
    results.append((not bad_hashes, "SNAPSHOT",
                    "every dossier's snapshot matches its declared sha256"
                    if not bad_hashes else f"hash mismatch: {', '.join(bad_hashes)}"))

    over = [f"{r.id} ({r.dossier_est} > {r.ceiling})" for r in rows if r.dossier_est > r.ceiling]
    results.append((not over, "CEILING",
                    "every dossier stays under its class ceiling"
                    if not over else f"over ceiling: {', '.join(over)}"))

    drifted = []
    for row in rows:
        if row.id in HISTORIC and abs(row.ratio - HISTORIC[row.id]) > HISTORIC_TOLERANCE:
            drifted.append(f"{row.id} {row.ratio:.2f} != {HISTORIC[row.id]:.2f}")
    missing = [i for i in HISTORIC if i not in {r.id for r in rows}]
    results.append((not drifted and not missing, "HISTORIC",
                    "both recorded ratios reproduce"
                    if not drifted and not missing
                    else f"drift: {'; '.join(drifted + [f'missing {m}' for m in missing])}"))

    classes = {r.cls for r in rows}
    below = [r for r in rows if r.source_est < r.ceiling]
    ok = len(classes) >= MIN_CLASSES and bool(below)
    results.append((ok, "THIRD_CLASS",
                    f"{len(classes)} classes, {len(below)} source(s) below their ceiling "
                    f"({', '.join(r.id for r in below) or 'none'})"
                    if ok else
                    f"{len(classes)} classes and {len(below)} sub-ceiling source(s): "
                    f"the claim cannot be tested yet"))

    floor = [r for r in rows if r.ratio > FALSIFIED_AT_OR_BELOW] if rows else []
    strongest = min(rows, key=lambda r: r.ratio) if rows else None
    ok = strongest is not None and strongest.ratio <= FALSIFIED_AT_OR_BELOW
    results.append((ok, "CONSTANT",
                    f"constant {CONSTANT_RATIO}x is falsified: {strongest.id} compresses at "
                    f"{strongest.ratio:.2f}x ({len(floor)} of {len(rows)} rows above {FALSIFIED_AT_OR_BELOW})"
                    if ok else
                    f"no dossier at or below {FALSIFIED_AT_OR_BELOW}x; the constant survives this corpus"))

    thin = [f"{r.id} ({r.chars_per_anchor:.0f})" for r in rows if r.chars_per_anchor < MIN_CHARS_PER_ANCHOR]
    results.append((not thin, "EVIDENCE_FLOOR",
                    f"every dossier spends at least {MIN_CHARS_PER_ANCHOR:.0f} chars per anchor"
                    if not thin else f"below the floor: {', '.join(thin)}"))

    results.append(_memo_check(rows))
    return results


def _memo_check(rows: list[Row]) -> tuple[bool, str, str]:
    if not MEMO.is_file():
        return (False, "MEMO", f"{MEMO.name} is missing")
    text = MEMO.read_text(encoding="utf-8")
    if MEMO_BEGIN not in text or MEMO_END not in text:
        return (False, "MEMO", "measured block markers are missing")
    block = text.split(MEMO_BEGIN, 1)[1].split(MEMO_END, 1)[0].strip()
    if block != table(rows):
        return (False, "MEMO", "measured block differs from the corpus; run --write-memo")
    return (True, "MEMO", "the memo's measured block matches the corpus")


def write_memo(rows: list[Row]) -> None:
    text = MEMO.read_text(encoding="utf-8")
    if MEMO_BEGIN not in text or MEMO_END not in text:
        raise SystemExit("FAIL  MEMO  measured block markers are missing")
    head, rest = text.split(MEMO_BEGIN, 1)
    _, tail = rest.split(MEMO_END, 1)
    with MEMO.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"{head}{MEMO_BEGIN}\n{table(rows)}\n{MEMO_END}{tail}")


def main(argv: list[str]) -> int:
    rows = measure()
    if not rows:
        print("no dossiers yet - nothing to measure")
        return 0

    if "--write-memo" in argv:
        write_memo(rows)
        print(f"wrote {table(rows).count(chr(10)) + 1} lines to {MEMO.relative_to(ROOT)}")
        return 0

    if "--check" in argv:
        results = check_block(rows)
        for ok, code, msg in results:
            print(f"{'PASS' if ok else 'FAIL'}  {code:<14} {msg}")
        failed = sum(1 for ok, _, _ in results if not ok)
        print(f"\n{len(results) - failed} passed, {failed} failed")
        return 0 if failed == 0 else 1

    print(table(rows))
    print()
    for r in rows:
        print(f"  {r.id:<34} {r.ratio:>6.2f}x  fill {r.fill:.3f}  {r.anchors} anchors  "
              f"{r.chars_per_anchor:.0f} chars/anchor")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
