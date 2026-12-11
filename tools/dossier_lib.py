"""Dossier primitives. Standard library only.

Three things live here, and nowhere else:

  parse_dossier   strict YAML-subset frontmatter (not YAML: a subset that fails loudly)
  estimate_tokens a deterministic size proxy, because "2,500 tokens" needs a rule
  resolve_anchor  a locator that points into a committed snapshot, never the live web

The design rule behind all three: a check must be reproducible offline, from the
repository alone. Anything that needs the network is not a gate.
"""

from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path

# --------------------------------------------------------------------------- #
# constants
# --------------------------------------------------------------------------- #

CLASS_CEILINGS = {
    "spec-section": 2200,
    "release-notes": 800,
    "rfc": 2500,
    "paper": 2500,
    "readme": 1500,
}
DEFAULT_CEILING = 2500

STATUSES = ("draft", "gold", "superseded")

# Explicit, short, and documented. This is a lint, not a moral judgement.
BANNED_WORDS = (
    "revolutionary",
    "cutting-edge",
    "game-changing",
    "groundbreaking",
    "world-class",
    "best-in-class",
    "state-of-the-art",
    "seamless",
    "seamlessly",
    "unparalleled",
    "transformative",
    "supercharge",
    "effortless",
    "next-generation",
)

RESERVED_MARKERS = {"UNVERIFIED"}

CITATION_RE = re.compile(r"\[([a-z][a-z0-9-]*[0-9])\]")
LOCATOR_RE = re.compile(r"^(?P<path>[^#]+)#L(?P<start>\d+)(?:-L?(?P<end>\d+))?$")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")


class DossierError(Exception):
    """A dossier is malformed. Carries a line number when one is known."""

    def __init__(self, message: str, line: int | None = None):
        self.message = message
        self.line = line
        super().__init__(f"line {line}: {message}" if line else message)


# --------------------------------------------------------------------------- #
# frontmatter
# --------------------------------------------------------------------------- #


def split_frontmatter(text: str) -> tuple[str, str]:
    """Return (frontmatter_source, body). The file must open with a --- fence."""
    if not text.startswith("---"):
        raise DossierError("file must start with a '---' fence")
    lines = text.splitlines(keepends=True)
    if lines[0].strip() != "---":
        raise DossierError("first line must be exactly '---'", 1)
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "".join(lines[1:i]), "".join(lines[i + 1 :])
    raise DossierError("unterminated frontmatter: no closing '---'")


def _split_kv(content: str, line: int) -> tuple[str, str]:
    idx = content.find(":")
    if idx <= 0:
        raise DossierError(f"expected 'key: value', got {content!r}", line)
    return content[:idx].strip(), content[idx + 1 :].strip()


def _scalar(raw: str):
    if raw == "":
        return None
    if raw in ("null", "~", "Null", "NULL"):
        return None
    if raw == "[]":
        return []
    if raw == "{}":
        return {}
    if raw.lower() == "true":
        return True
    if raw.lower() == "false":
        return False
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


def _rows(source: str) -> list[tuple[int, str, int]]:
    rows = []
    for n, line in enumerate(source.splitlines(), start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if "\t" in line[:indent]:
            raise DossierError("tabs are not allowed for indentation", n)
        if indent % 2:
            raise DossierError(f"indentation must be a multiple of 2, got {indent}", n)
        rows.append((indent, line.strip(), n))
    return rows


def _parse_map(rows, i, indent):
    out = {}
    while i < len(rows) and rows[i][0] == indent:
        _, content, line = rows[i]
        if content.startswith("- "):
            raise DossierError("list item where a key was expected", line)
        key, rest = _split_kv(content, line)
        if key in out:
            raise DossierError(f"duplicate key {key!r}", line)
        i += 1
        if rest:
            out[key] = _scalar(rest)
        elif i < len(rows) and rows[i][0] > indent:
            out[key], i = _parse_block(rows, i, rows[i][0])
        else:
            out[key] = None
    return out, i


def _parse_list(rows, i, indent):
    out = []
    while i < len(rows) and rows[i][0] == indent and rows[i][1].startswith("- "):
        _, content, line = rows[i]
        item = content[2:].strip()
        i += 1
        if not item:
            if i < len(rows) and rows[i][0] > indent:
                value, i = _parse_block(rows, i, rows[i][0])
            else:
                value = None
            out.append(value)
            continue
        head, sep, rest = item.partition(":")
        is_map = bool(sep) and not head.strip().startswith(("http", "https")) and " " not in head.strip()
        if not is_map:
            out.append(_scalar(item))
            continue
        entry: dict = {}
        if rest.strip():
            entry[head.strip()] = _scalar(rest.strip())
        elif i < len(rows) and rows[i][0] > indent + 2:
            entry[head.strip()], i = _parse_block(rows, i, rows[i][0])
        else:
            entry[head.strip()] = None
        if i < len(rows) and rows[i][0] > indent and not rows[i][1].startswith("- "):
            more, i = _parse_map(rows, i, rows[i][0])
            entry.update(more)
        out.append(entry)
    return out, i


def _parse_block(rows, i, indent):
    if i < len(rows) and rows[i][0] == indent and rows[i][1].startswith("- "):
        return _parse_list(rows, i, indent)
    return _parse_map(rows, i, indent)


def parse_frontmatter(source: str) -> dict:
    rows = _rows(source)
    if not rows:
        raise DossierError("frontmatter is empty")
    if rows[0][0] != 0:
        raise DossierError("top-level keys must start at column 0", rows[0][2])
    value, i = _parse_block(rows, 0, 0)
    if i != len(rows):
        raise DossierError(f"unexpected content at {rows[i][1]!r}", rows[i][2])
    if not isinstance(value, dict):
        raise DossierError("frontmatter must be a mapping")
    return value


def parse_dossier(path: Path) -> tuple[dict, str]:
    text = Path(path).read_text(encoding="utf-8")
    source, body = split_frontmatter(text)
    return parse_frontmatter(source), body


# --------------------------------------------------------------------------- #
# size
# --------------------------------------------------------------------------- #


def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def estimate_tokens(text: str) -> int:
    """Deterministic proxy: 4 characters per token, rounded up.

    Not a tokenizer. The point is that two people, and two machines, compute the
    same number from the same bytes — so a ceiling breach cannot be argued about.
    """
    return math.ceil(len(text) / 4)


def word_count(text: str) -> int:
    return len(text.split())


def count_entries(text: str) -> int:
    """Count top-level list items; a changelog entry is a line starting with '- '.

    This is the denominator of a coverage claim: naive on purpose and visible on
    purpose. If a release changes how it writes entries, its coverage arithmetic
    changes with it, and that is something a reader should be able to see.
    """
    return sum(1 for line in text.splitlines() if line.startswith("- "))


# --------------------------------------------------------------------------- #
# anchors
# --------------------------------------------------------------------------- #


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_locator(locator: str) -> tuple[str, int, int]:
    m = LOCATOR_RE.match(str(locator or "").strip())
    if not m:
        raise DossierError(f"locator must look like path#L12-L18, got {locator!r}")
    start = int(m.group("start"))
    end = int(m.group("end") or start)
    if start < 1 or end < start:
        raise DossierError(f"locator range is inverted or empty: {locator!r}")
    return m.group("path"), start, end


def resolve_anchor(root: Path, locator: str) -> str:
    """Return the snapshot text the locator names. Offline, always."""
    rel, start, end = parse_locator(locator)
    target = (Path(root) / rel).resolve()
    root_resolved = Path(root).resolve()
    if root_resolved not in target.parents and target != root_resolved:
        raise DossierError(f"locator escapes the repository: {rel}")
    if not target.is_file():
        raise DossierError(f"snapshot not found: {rel}")
    lines = target.read_text(encoding="utf-8").splitlines()
    if end > len(lines):
        raise DossierError(f"{rel} has {len(lines)} lines, locator wants L{end}")
    return "\n".join(lines[start - 1 : end])


# --------------------------------------------------------------------------- #
# ledger
# --------------------------------------------------------------------------- #


def read_jsonl(path: Path) -> list[dict]:
    if not Path(path).is_file():
        return []
    out = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            import json

            out.append(json.loads(line))
        except ValueError as exc:
            raise DossierError(f"{path.name}:{n} is not JSON: {exc}") from exc
    return out
