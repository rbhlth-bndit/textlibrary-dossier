"""Accept a dossier, or refuse it.

  accept.py check <dossier.md> [--root DIR]   structural gates; exit 1 on any ERROR
  accept.py score <dossier.md> <answers.json>  the 4-of-5 gate
  accept.py selftest                           every gate, proved by a falsifier

What this cannot do: enforce that the answering agent had no web access. That is
a harness promise, declared in the answers file and checked for declaration only.
Saying so is cheaper than pretending otherwise.
"""

from __future__ import annotations

import json
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dossier_lib import (  # noqa: E402
    BANNED_WORDS,
    CITATION_RE,
    CLASS_CEILINGS,
    DEFAULT_CEILING,
    ID_RE,
    RESERVED_MARKERS,
    STATUSES,
    DossierError,
    count_entries,
    estimate_tokens,
    normalise,
    parse_dossier,
    parse_locator,
    read_jsonl,
    resolve_anchor,
    sha256_file,
    word_count,
)

REQUIRED = ("id", "title", "class", "domain", "status", "source", "date_range",
            "supersedes", "depends_on", "references", "gaps", "anchors")
SOURCE_REQUIRED = ("url", "kind", "retrieved", "snapshot", "sha256")
ANCHOR_REQUIRED = ("id", "claim", "quote", "locator")


@dataclass
class Finding:
    level: str  # ERROR | WARN
    code: str
    msg: str

    def __str__(self) -> str:
        return f"{self.level:<5} {self.code:<18} {self.msg}"


def _err(code: str, msg: str) -> Finding:
    return Finding("ERROR", code, msg)


def _warn(code: str, msg: str) -> Finding:
    return Finding("WARN", code, msg)


def check(dossier_path: Path, root: Path | None = None) -> tuple[list[Finding], dict, str]:
    dossier_path = Path(dossier_path).resolve()
    root = Path(root).resolve() if root else dossier_path.parent.parent
    findings: list[Finding] = []

    try:
        fm, body = parse_dossier(dossier_path)
    except DossierError as exc:
        return [_err("FRONTMATTER", str(exc))], {}, ""

    for key in REQUIRED:
        if key not in fm:
            findings.append(_err("FIELD_MISSING", f"frontmatter has no {key!r}"))

    dossier_id = str(fm.get("id") or "")
    if not ID_RE.match(dossier_id):
        findings.append(_err("ID_INVALID", f"id {dossier_id!r} must match {ID_RE.pattern}"))

    status = str(fm.get("status") or "")
    if status not in STATUSES:
        findings.append(_err("STATUS_INVALID", f"status {status!r} not in {STATUSES}"))

    klass = str(fm.get("class") or "")
    ceiling = CLASS_CEILINGS.get(klass)
    if ceiling is None:
        findings.append(_err("CLASS_UNKNOWN", f"class {klass!r} not in {sorted(CLASS_CEILINGS)}"))
        ceiling = DEFAULT_CEILING

    for listfield in ("depends_on", "references", "gaps"):
        value = fm.get(listfield)
        if listfield in fm and not isinstance(value, list):
            findings.append(_err("FIELD_TYPE", f"{listfield} must be a list (use [] when empty)"))

    # ---- source snapshot ---------------------------------------------------
    source = fm.get("source")
    if not isinstance(source, dict):
        findings.append(_err("SOURCE_INVALID", "source must be a mapping"))
        source = {}
    for key in SOURCE_REQUIRED:
        if not source.get(key):
            findings.append(_err("SOURCE_FIELD", f"source.{key} is required"))
    snapshot_rel = str(source.get("snapshot") or "")
    if snapshot_rel:
        snapshot_path = root / snapshot_rel
        if not snapshot_path.is_file():
            findings.append(_err("SNAPSHOT_MISSING", f"snapshot not found: {snapshot_rel}"))
        else:
            actual = sha256_file(snapshot_path)
            declared = str(source.get("sha256") or "").lower()
            if actual != declared:
                findings.append(_err(
                    "SNAPSHOT_HASH",
                    f"sha256 mismatch: declared {declared[:12]}… actual {actual[:12]}…",
                ))

    # ---- anchors -----------------------------------------------------------
    anchors = fm.get("anchors")
    anchor_ids: set[str] = set()
    if not isinstance(anchors, list) or not anchors:
        findings.append(_err("ANCHORS_MISSING", "anchors must be a non-empty list"))
        anchors = []
    for idx, anchor in enumerate(anchors, start=1):
        where = f"anchors[{idx}]"
        if not isinstance(anchor, dict):
            findings.append(_err("ANCHOR_INVALID", f"{where} must be a mapping"))
            continue
        for key in ANCHOR_REQUIRED:
            if not anchor.get(key):
                findings.append(_err("ANCHOR_FIELD", f"{where}.{key} is required"))
        aid = str(anchor.get("id") or "")
        if aid:
            if not ID_RE.match(aid):
                findings.append(_err("ANCHOR_ID", f"{where}.id {aid!r} is not a valid anchor id"))
            if aid in anchor_ids:
                findings.append(_err("ANCHOR_DUPLICATE", f"anchor id {aid!r} used twice"))
            anchor_ids.add(aid)
        locator = str(anchor.get("locator") or "")
        quote = str(anchor.get("quote") or "")
        if not locator or not quote:
            continue
        try:
            loc_path, _, _ = parse_locator(locator)
            if snapshot_rel and loc_path != snapshot_rel:
                findings.append(_err(
                    "ANCHOR_OFF_SOURCE",
                    f"{where} points at {loc_path!r}, not source.snapshot {snapshot_rel!r}",
                ))
            window = resolve_anchor(root, locator)
        except DossierError as exc:
            findings.append(_err("ANCHOR_UNRESOLVED", f"{where}: {exc}"))
            continue
        if normalise(quote) not in normalise(window):
            findings.append(_err(
                "ANCHOR_QUOTE",
                f"{where}: quote not found inside {locator}",
            ))

    # ---- citations ---------------------------------------------------------
    cited = {m.group(1) for m in CITATION_RE.finditer(body)}
    cited -= RESERVED_MARKERS
    for aid in sorted(anchor_ids - cited):
        findings.append(_err("ANCHOR_UNCITED", f"anchor {aid!r} is never cited in the body"))
    for cid in sorted(cited - anchor_ids):
        findings.append(_err("CITATION_UNKNOWN", f"body cites [{cid}], which is not an anchor"))

    # ---- prose lint --------------------------------------------------------
    haystack = f"{body}\n" + "\n".join(str(a.get("claim") or "") for a in anchors if isinstance(a, dict))
    lowered = haystack.lower()
    for word in BANNED_WORDS:
        if word in lowered:
            findings.append(_err("BANNED_WORD", f"marketing term {word!r} present"))

    # ---- size --------------------------------------------------------------
    text = dossier_path.read_text(encoding="utf-8")
    est = estimate_tokens(text)
    if est > ceiling:
        findings.append(_err(
            "TOKEN_CEILING",
            f"~{est} est. tokens > {ceiling} for class {klass!r} "
            f"({word_count(text)} words, {len(text)} chars)",
        ))

    # ---- coverage (release-notes only) ------------------------------------
    #
    # A changelog dossier is a triage. Without a denominator, "v0.1.0" reads as
    # complete when it may carry five of seventy-six entries. The denominator is
    # counted from the snapshot, not taken on trust.
    if klass == "release-notes":
        cov = fm.get("coverage")
        if not isinstance(cov, dict):
            findings.append(_err(
                "COVERAGE_MISSING",
                "class release-notes requires coverage: {retained: n, total: m}",
            ))
        else:
            declared_total = None
            try:
                declared_total = int(cov.get("total"))
            except (TypeError, ValueError):
                findings.append(_err("COVERAGE_TOTAL", f"coverage.total is not an integer: {cov.get('total')!r}"))
            snap_path = root / snapshot_rel if snapshot_rel else None
            if declared_total is not None and snap_path and snap_path.is_file():
                actual_total = count_entries(snap_path.read_text(encoding="utf-8"))
                if declared_total != actual_total:
                    findings.append(_err(
                        "COVERAGE_TOTAL",
                        f"coverage.total={declared_total} but the snapshot has {actual_total} list entries",
                    ))
            try:
                retained = int(cov.get("retained"))
            except (TypeError, ValueError):
                retained = None
            if retained is None or retained < 1:
                findings.append(_err("COVERAGE_RETAINED", f"coverage.retained is not a positive integer: {cov.get('retained')!r}"))
            elif declared_total is not None and retained > declared_total:
                findings.append(_err("COVERAGE_RETAINED", f"retained {retained} exceeds total {declared_total}"))

    # ---- supersession ledger ----------------------------------------------
    ledger_path = root / "ledger" / "supersedes.jsonl"
    try:
        ledger = read_jsonl(ledger_path)
    except DossierError as exc:
        findings.append(_err("LEDGER_INVALID", str(exc)))
        ledger = []

    supersedes = fm.get("supersedes")
    if supersedes:
        prior = str(supersedes)
        prior_path = root / "dossiers" / f"{prior}.md"
        if not prior_path.is_file():
            findings.append(_err("SUPERSEDES_UNKNOWN", f"supersedes {prior!r} has no dossiers/{prior}.md"))
        match = [e for e in ledger if e.get("from") == prior and e.get("to") == dossier_id]
        if not match:
            findings.append(_err("LEDGER_MISSING", f"no ledger entry {prior} -> {dossier_id}"))
        for entry in match:
            for key in ("human", "pr", "date", "reason"):
                if not entry.get(key):
                    findings.append(_err("LEDGER_FIELD", f"ledger entry for {prior} lacks {key!r}"))

    if status == "superseded":
        if not any(e.get("from") == dossier_id for e in ledger):
            findings.append(_err("LEDGER_MISSING", f"{dossier_id} is superseded but no ledger entry names it"))

    return findings, fm, body


def score(dossier_path: Path, answers_path: Path) -> list[Finding]:
    findings: list[Finding] = []
    fm, _ = parse_dossier(dossier_path)
    try:
        answers = json.loads(Path(answers_path).read_text(encoding="utf-8"))
    except ValueError as exc:
        return [_err("ANSWERS_JSON", str(exc))]

    if answers.get("dossier") != fm.get("id"):
        findings.append(_err("ANSWERS_DOSSIER", "answers file is for a different dossier"))

    protocol = answers.get("protocol") or {}
    if protocol.get("dossier_only") is not True:
        findings.append(_err("PROTOCOL", "answers must declare protocol.dossier_only = true"))
    if protocol.get("web") is not False:
        findings.append(_err("PROTOCOL", "answers must declare protocol.web = false"))

    questions = answers.get("questions")
    if not isinstance(questions, list) or len(questions) != 5:
        findings.append(_err("QUESTIONS", "exactly 5 held-out questions are required"))
        return findings
    for idx, q in enumerate(questions, start=1):
        for key in ("prompt", "expected", "answer", "correct"):
            if key not in q:
                findings.append(_err("QUESTION_FIELD", f"question {idx} lacks {key!r}"))
    correct = sum(1 for q in questions if q.get("correct") is True)
    if correct < 4:
        findings.append(_err("SCORE", f"{correct}/5 correct; 4/5 is the floor"))
    else:
        findings.append(Finding("PASS", "SCORE", f"{correct}/5 correct - Gold threshold met"))
    return findings


# --------------------------------------------------------------------------- #
# selftest: one falsifier per gate
# --------------------------------------------------------------------------- #

GOOD_BODY = """\
## What the source says

The fixture states a single fact: ALPHA BETA GAMMA [a1]. Nothing else is claimable
from three lines of text, and that is the point of the fixture.

Unresolved: whether the fixture is representative. [UNVERIFIED]
"""

RN_SRC = "- Added thing one\n- Added thing two\n- Added thing three\n"
RN_ANCHORS = (
    "  - id: a1\n"
    "    claim: One added thing.\n"
    '    quote: "- Added thing one"\n'
    "    locator: sources/fixture.txt#L1-L1\n"
)
RN_BODY = "Added thing one [a1].\n"


def _fixture(root: Path, *, body: str = GOOD_BODY, hash_ok: bool = True,
             anchors: str | None = None, supersedes: str | None = None,
             klass: str = "spec-section", coverage: tuple[int, int] | None = None,
             source_text: str = "ALPHA BETA GAMMA\nsecond line\nthird line\n") -> Path:
    snapshot = root / "sources" / "fixture.txt"
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    snapshot.write_text(source_text, encoding="utf-8")
    digest = sha256_file(snapshot) if hash_ok else "0" * 64
    anchors = anchors if anchors is not None else (
        "  - id: a1\n"
        "    claim: The fixture states ALPHA BETA GAMMA.\n"
        '    quote: "ALPHA BETA GAMMA"\n'
        "    locator: sources/fixture.txt#L1-L2\n"
    )
    cov_block = ""
    if coverage is not None:
        cov_block = f"coverage:\n  retained: {coverage[0]}\n  total: {coverage[1]}\n"
    text = (
        "---\n"
        "id: fixture-good\n"
        "title: Fixture dossier\n"
        f"class: {klass}\n"
        "domain: fixtures\n"
        "status: draft\n"
        "source:\n"
        "  url: https://example.invalid/spec.txt\n"
        "  kind: spec\n"
        "  retrieved: 2026-12-10\n"
        "  snapshot: sources/fixture.txt\n"
        f"  sha256: {digest}\n"
        "date_range: 2025-01-01..2025-02-01\n"
        f"supersedes: {supersedes or 'null'}\n"
        "depends_on: []\n"
        "references: []\n"
        "gaps: []\n"
        f"{cov_block}"
        "anchors:\n"
        f"{anchors}"
        "---\n\n"
        f"{body}"
    )
    path = root / "dossiers" / "fixture-good.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _codes(findings: list[Finding]) -> set[str]:
    return {f.code for f in findings if f.level == "ERROR"}


def selftest() -> int:
    cases: list[tuple[str, dict, set[str] | None, bool]] = [
        ("good dossier passes", {}, None, True),
        ("missing anchors fails", {"anchors": "x: 1\n"}, {"FRONTMATTER", "ANCHORS_MISSING"}, False),
        ("bad hash fails", {"hash_ok": False}, {"SNAPSHOT_HASH"}, False),
        ("quote outside range fails", {"anchors": (
            "  - id: a1\n"
            "    claim: x\n"
            '    quote: "NOT IN THE SOURCE"\n'
            "    locator: sources/fixture.txt#L1-L2\n"
        )}, {"ANCHOR_QUOTE"}, False),
        ("uncited anchor fails", {"body": "No citations here.\n"}, {"ANCHOR_UNCITED"}, False),
        ("unknown citation fails", {"body": "Cite [a9] only.\n", "anchors": (
            "  - id: a1\n"
            "    claim: x\n"
            '    quote: "ALPHA BETA GAMMA"\n'
            "    locator: sources/fixture.txt#L1-L2\n"
        )}, {"CITATION_UNKNOWN", "ANCHOR_UNCITED"}, False),
        ("marketing word fails", {"body": "A revolutionary ALPHA BETA GAMMA [a1].\n"},
         {"BANNED_WORD"}, False),
        ("off-source anchor fails", {"anchors": (
            "  - id: a1\n"
            "    claim: x\n"
            '    quote: "ALPHA BETA GAMMA"\n'
            "    locator: sources/other.txt#L1-L1\n"
        )}, {"ANCHOR_OFF_SOURCE", "ANCHOR_UNRESOLVED"}, False),
        ("over-ceiling class fails", {"body": "word " * 4000 + "\n"}, {"TOKEN_CEILING"}, False),
        ("supersedes without ledger fails", {"supersedes": "fixture-prior"},
         {"SUPERSEDES_UNKNOWN", "LEDGER_MISSING"}, False),
        ("release-notes without coverage fails",
         {"klass": "release-notes", "source_text": RN_SRC, "anchors": RN_ANCHORS, "body": RN_BODY},
         {"COVERAGE_MISSING"}, False),
        ("coverage with a false denominator fails",
         {"klass": "release-notes", "source_text": RN_SRC, "anchors": RN_ANCHORS,
          "body": RN_BODY, "coverage": (2, 99)},
         {"COVERAGE_TOTAL"}, False),
        ("honest coverage passes",
         {"klass": "release-notes", "source_text": RN_SRC, "anchors": RN_ANCHORS,
          "body": RN_BODY, "coverage": (2, 3)},
         None, True),
    ]

    passed = failed = 0
    for name, kwargs, expect_codes, should_pass in cases:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path = _fixture(root, **kwargs)
            findings, _, _ = check(path, root)
            codes = _codes(findings)
            ok = (not codes) if should_pass else bool(codes & (expect_codes or set()))
            status = "PASS" if ok else "FAIL"
            if ok:
                passed += 1
            else:
                failed += 1
            detail = "" if ok else f"  got {sorted(codes)} want {expect_codes}"
            print(f"{status}  {name}{detail}")

    # score gate
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        path = _fixture(root)
        base = {"dossier": "fixture-good", "protocol": {"dossier_only": True, "web": False, "model": "fixture"}}
        qs = [{"prompt": f"q{i}", "expected": "e", "answer": "a", "correct": True} for i in range(5)]
        for label, payload, should_pass in [
            ("score 5/5 passes", {**base, "questions": qs}, True),
            ("score 3/5 fails", {**base, "questions": [dict(q, correct=(i < 3)) for i, q in enumerate(qs)]}, False),
            ("declared web access fails", {**base, "protocol": {"dossier_only": True, "web": True},
                                           "questions": qs}, False),
        ]:
            answers = root / "answers.json"
            answers.write_text(json.dumps(payload), encoding="utf-8")
            codes = _codes(score(path, answers))
            ok = (not codes) if should_pass else bool(codes)
            print(f"{'PASS' if ok else 'FAIL'}  {label}")
            passed, failed = (passed + 1, failed) if ok else (passed, failed + 1)

    print(f"\n{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "check":
        if len(argv) < 3:
            print("usage: accept.py check <dossier.md> [--root DIR]")
            return 2
        root = None
        if "--root" in argv:
            root = Path(argv[argv.index("--root") + 1])
        findings, fm, _ = check(Path(argv[2]), root)
        for f in findings:
            print(f)
        errors = [f for f in findings if f.level == "ERROR"]
        print(f"\n{fm.get('id', '?')}: {len(errors)} error(s)")
        return 0 if not errors else 1
    if cmd == "score":
        if len(argv) < 4:
            print("usage: accept.py score <dossier.md> <answers.json>")
            return 2
        findings = score(Path(argv[2]), Path(argv[3]))
        for f in findings:
            print(f)
        return 0 if not [f for f in findings if f.level == "ERROR"] else 1
    if cmd == "selftest":
        return selftest()
    print(f"unknown command {cmd!r}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
