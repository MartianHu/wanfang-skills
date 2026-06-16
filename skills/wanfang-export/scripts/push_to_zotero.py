#!/usr/bin/env python3
"""Push a citation (RIS / BibTeX / RDF / EndNote) to a locally running Zotero
Standalone via its Connector API at 127.0.0.1:23119.

The endpoint is the same one the Zotero Connector browser extension uses, so
no Web API key is required as long as the desktop app is open.

Usage:
    python push_to_zotero.py --ris "$(cat result.ris)"
    python push_to_zotero.py --ris-file result.ris --collection "Wanfang/AI"
    python push_to_zotero.py --bibtex-file paper.bib

Exit codes:
    0  success
    1  Zotero not reachable
    2  bad request (HTTP 4xx)
    3  Zotero rejected the payload (HTTP 5xx or non-OK response body)
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ZOTERO_BASE = "http://127.0.0.1:23119"
SAVE_ITEMS_URL = f"{ZOTERO_BASE}/connector/saveItems"
IMPORT_URL = f"{ZOTERO_BASE}/connector/import"


def _post(url: str, body: bytes, headers: dict[str, str]) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read() or b""
    except urllib.error.URLError as e:
        print(f"[push_to_zotero] Cannot reach Zotero at {ZOTERO_BASE}: {e}", file=sys.stderr)
        print("[push_to_zotero] Make sure Zotero desktop is running.", file=sys.stderr)
        sys.exit(1)


def _read_payload(text: str | None, file: str | None) -> str:
    if text is not None:
        return text
    if file is not None:
        return Path(file).read_text(encoding="utf-8")
    print("[push_to_zotero] Need one of --ris / --ris-file / --bibtex / --bibtex-file", file=sys.stderr)
    sys.exit(2)


def push_via_import(payload: str, fmt: str) -> dict:
    """Use /connector/import — Zotero auto-detects the format from the body.
    Works for RIS, BibTeX, RDF, EndNote XML, NBIB, Wikipedia citation, etc.
    """
    content_type = {
        "ris": "application/x-research-info-systems",
        "bibtex": "application/x-bibtex",
        "rdf": "application/rdf+xml",
        "endnote": "application/x-endnote-refer",
    }.get(fmt, "text/plain")

    status, body = _post(
        IMPORT_URL,
        payload.encode("utf-8"),
        {
            "Content-Type": content_type,
            "User-Agent": "wanfang-skills/0.1",
            "Accept": "application/json",
        },
    )
    if status == 201 or status == 200:
        try:
            data = json.loads(body or b"[]")
        except json.JSONDecodeError:
            data = {"raw": body.decode("utf-8", errors="replace")}
        return {"ok": True, "items": data}
    elif 400 <= status < 500:
        print(f"[push_to_zotero] Zotero rejected request: HTTP {status}", file=sys.stderr)
        print(body.decode("utf-8", errors="replace"), file=sys.stderr)
        sys.exit(2)
    else:
        print(f"[push_to_zotero] Zotero server error: HTTP {status}", file=sys.stderr)
        print(body.decode("utf-8", errors="replace"), file=sys.stderr)
        sys.exit(3)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    grp = p.add_mutually_exclusive_group(required=True)
    grp.add_argument("--ris", help="RIS text passed inline")
    grp.add_argument("--ris-file", help="Path to a .ris file")
    grp.add_argument("--bibtex", help="BibTeX text passed inline")
    grp.add_argument("--bibtex-file", help="Path to a .bib file")
    grp.add_argument("--endnote-file", help="Path to an EndNote XML / .enw file")
    p.add_argument("--collection", help="Optional collection name (Zotero will place item there)")
    args = p.parse_args()

    if args.ris is not None or args.ris_file is not None:
        fmt = "ris"
        payload = _read_payload(args.ris, args.ris_file)
    elif args.bibtex is not None or args.bibtex_file is not None:
        fmt = "bibtex"
        payload = _read_payload(args.bibtex, args.bibtex_file)
    elif args.endnote_file is not None:
        fmt = "endnote"
        payload = _read_payload(None, args.endnote_file)
    else:
        # argparse 'required=True' already prevents this branch
        sys.exit(2)

    if args.collection:
        # Zotero's /connector/import doesn't accept a collection name directly;
        # leave a marker the user can post-process. The Connector extension
        # itself assigns target collection via cookie; doing the same here would
        # add too much surface area for a small helper.
        print(
            f"[push_to_zotero] Note: --collection={args.collection!r} is not forwarded — "
            "imported item lands in 'My Library'. Move it manually or open a PR.",
            file=sys.stderr,
        )

    result = push_via_import(payload, fmt)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
