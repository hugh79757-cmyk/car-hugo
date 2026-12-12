#!/usr/bin/env python3
"""Re-mirror hygiene for static snapshot sites.

A re-mirror can recreate percent-encoded directory names such as
``%EC%B6%94%EC%B2%9C``. Browsers request the decoded path, so Cloudflare serves
the SPA/index fallback instead of the post (canonical becomes the homepage).
Run this after every mirror/restore before committing or deploying.

What it does:
  1. rename every path component containing percent escapes to its decoded name
     (``urllib.parse.unquote``), deepest paths first;
  2. rewrite percent-encoded URL path literals in HTML/XML/JSON/text files,
     but only when the decoded path exists in the snapshot (no blind decoding
     of unrelated percent escapes such as query strings or prose).

Usage:
    python3 scripts/unquote_mirror_paths.py --root . --dry-run
    python3 scripts/unquote_mirror_paths.py --root .
"""

from __future__ import annotations

import argparse
import pathlib
import re

from urllib.parse import unquote

SKIP_DIRS = {".git", ".wrangler", "node_modules"}
TEXT_SUFFIXES = {".html", ".xml", ".json", ".txt", ".md", ".webmanifest"}
PERCENT_ESCAPE = re.compile(r"%[0-9A-Fa-f]{2}")


def decoded_name(name: str) -> str:
    """Return the unquoted name, or the original when nothing changes."""
    result = unquote(name)
    return result if result != name and PERCENT_ESCAPE.search(name) else name


def is_skipped(path: pathlib.Path, root: pathlib.Path) -> bool:
    return any(part in SKIP_DIRS for part in path.relative_to(root).parts)


def rename_paths(root: pathlib.Path, dry_run: bool) -> set[str]:
    """Rename encoded paths and return the encoded literals that were seen."""
    encoded = sorted(
        (
            p
            for p in root.rglob("*")
            if PERCENT_ESCAPE.search(p.name) and not is_skipped(p, root)
        ),
        key=lambda p: len(p.parts),
        reverse=True,
    )
    literals: set[str] = set()
    for path in encoded:
        literals.add(path.name)
        target = path.with_name(decoded_name(path.name))
        if target == path:
            continue
        if target.exists():
            print(f"SKIP (target exists): {path.relative_to(root)}")
            continue
        print(f"RENAME: {path.relative_to(root)} -> {target.relative_to(root)}")
        if not dry_run:
            path.rename(target)
    return literals


def rewrite_literals(root: pathlib.Path, literals: set[str], dry_run: bool) -> int:
    """Replace known encoded path literals in text files with decoded names."""
    replacements = sorted(
        ((literal, unquote(literal)) for literal in literals),
        key=lambda pair: len(pair[0]),
        reverse=True,
    )
    changed = 0
    for path in sorted(root.rglob("*")):
        if (
            not path.is_file()
            or path.suffix.lower() not in TEXT_SUFFIXES
            or is_skipped(path, root)
        ):
            continue
        original = path.read_text(encoding="utf-8")
        current = original
        for encoded, decoded in replacements:
            current = current.replace(encoded, decoded)
        if current != original:
            print(f"REWRITE: {path.relative_to(root)}")
            if not dry_run:
                path.write_text(current, encoding="utf-8")
            changed += 1
    return changed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="snapshot root (default: .)")
    parser.add_argument("--dry-run", action="store_true", help="print only")
    args = parser.parse_args()

    root = pathlib.Path(args.root).resolve()
    if not root.is_dir():
        parser.error(f"not a directory: {root}")

    literals = rename_paths(root, args.dry_run)
    rewritten = rewrite_literals(root, literals, args.dry_run)
    mode = "dry-run" if args.dry_run else "applied"
    print(f"[{mode}] encoded_literals={len(literals)} rewritten_files={rewritten}")


if __name__ == "__main__":
    main()
