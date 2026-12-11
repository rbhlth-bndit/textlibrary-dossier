"""Watch the sources a dossier pins, and propose a revision when one moves.

  stale_check.py                 offline: verify every snapshot still hashes true
  stale_check.py --online        fetch each source.url and compare to the snapshot
  stale_check.py --only <id>     one dossier

Offline mode proves the repository is internally consistent. It cannot prove the
upstream is unchanged — that requires the network, and so it is opt-in and
reported separately. A proposal is never a transition: it appends to
ledger/proposals.jsonl and waits for a human.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dossier_lib import DossierError, parse_dossier, sha256_file  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROPOSALS = ROOT / "ledger" / "proposals.jsonl"
UA = "TextLibrary-Dossier/stale-check (local, read-only)"


def _propose(record: dict) -> bool:
    """Append once. Returns True if this observation is new."""
    PROPOSALS.parent.mkdir(parents=True, exist_ok=True)
    existing = set()
    if PROPOSALS.is_file():
        for line in PROPOSALS.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                prior = json.loads(line)
            except ValueError:
                continue
            existing.add((prior.get("dossier"), prior.get("upstream_sha256")))
    key = (record.get("dossier"), record.get("upstream_sha256"))
    if key in existing:
        return False
    with PROPOSALS.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")
    return True


def _fetch(url: str, timeout: float) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - explicit user run
        return resp.read(8 * 1024 * 1024)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Detect stale sources behind dossiers.")
    ap.add_argument("--online", action="store_true", help="also fetch source.url and compare")
    ap.add_argument("--only", default="", help="restrict to one dossier id")
    ap.add_argument("--timeout", type=float, default=15.0)
    args = ap.parse_args(argv)

    dossiers = sorted((ROOT / "dossiers").glob("*.md"))
    if not dossiers:
        print("no dossiers yet - nothing to check")
        return 0

    drifted = 0
    checked = 0
    for path in dossiers:
        try:
            fm, _ = parse_dossier(path)
        except DossierError as exc:
            print(f"ERROR  {path.name}: {exc}")
            drifted += 1
            continue
        dossier_id = str(fm.get("id") or path.stem)
        if args.only and dossier_id != args.only:
            continue
        source = fm.get("source") or {}
        snapshot = ROOT / str(source.get("snapshot") or "")
        declared = str(source.get("sha256") or "")
        checked += 1

        if not snapshot.is_file():
            print(f"MISSING  {dossier_id}: snapshot {snapshot.name} is not present")
            drifted += 1
            continue
        actual = sha256_file(snapshot)
        if actual != declared:
            print(f"TAMPERED {dossier_id}: local snapshot no longer matches its declared hash")
            drifted += 1
            continue
        print(f"INTACT   {dossier_id}: snapshot matches sha256 {actual[:12]}…")

        if not args.online:
            continue
        url = str(source.get("url") or "")
        if not url.startswith(("http://", "https://")):
            print(f"SKIP     {dossier_id}: source.url is not fetchable offline ({url!r})")
            continue
        try:
            upstream = _fetch(url, args.timeout)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"UNREAD   {dossier_id}: could not fetch upstream ({exc})")
            continue
        upstream_sha = hashlib.sha256(upstream).hexdigest()
        if upstream_sha == declared:
            print(f"CURRENT  {dossier_id}: upstream still matches the snapshot")
            continue
        drifted += 1
        record = {
            "dossier": dossier_id,
            "url": url,
            "observed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "snapshot_sha256": declared,
            "upstream_sha256": upstream_sha,
            "proposal": "review_supersede",
        }
        new = _propose(record)
        print(f"DRIFTED  {dossier_id}: upstream {upstream_sha[:12]}… != snapshot {declared[:12]}…"
              f"{'' if new else '  (already proposed)'}")

    if args.online:
        print(f"\n{checked} checked, {drifted} needing attention (online mode)")
    else:
        print(f"\n{checked} checked, {drifted} needing attention (offline; upstream not contacted)")
    return 0 if drifted == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
