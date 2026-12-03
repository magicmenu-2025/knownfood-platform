#!/usr/bin/env python3
"""Verify the complete, immutable LibreKitchen snapshot without network access."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath
from typing import Any

REPOSITORY = "dusty-dequine/librekitchen-platform"
COMMIT = "55d8fe249e50c3653e953f1ebd2d223f025ed371"
TREE = "14e3ec4cd821641506115baabef46fe371ee04c5"
FILE_COUNT = 220
TOTAL_BYTES = 1_794_486
REPO_ROOT = Path(__file__).resolve().parents[1]


def git_hash(kind: str, content: bytes) -> str:
    """Hash Git's object header and exact bytes; do not normalize newlines."""
    header = f"{kind} {len(content)}\0".encode("ascii")
    return hashlib.sha1(header + content).hexdigest()


def tree_hash(entries: list[dict[str, Any]]) -> str:
    """Reconstruct the root Git tree, including directory and executable modes."""
    root: dict[str, Any] = {}
    for entry in entries:
        parts = PurePosixPath(entry["path"]).parts
        directory = root
        for name in parts[:-1]:
            child = directory.setdefault(name, {})
            if not isinstance(child, dict):
                raise ValueError(f"Manifest path conflict: {entry['path']}")
            directory = child
        if parts[-1] in directory:
            raise ValueError(f"Manifest path conflict: {entry['path']}")
        directory[parts[-1]] = (entry["mode"], entry["sha"])

    def encode_tree(directory: dict[str, Any]) -> str:
        objects = []
        for name, value in directory.items():
            is_tree = isinstance(value, dict)
            mode, digest = ("40000", encode_tree(value)) if is_tree else value
            raw_name = name.encode("utf-8")
            sort_key = raw_name + (b"/" if is_tree else b"")
            payload = mode.encode("ascii") + b" " + raw_name + b"\0"
            objects.append((sort_key, payload + bytes.fromhex(digest)))
        return git_hash("tree", b"".join(item[1] for item in sorted(objects)))

    return encode_tree(root)


def load_manifest(path: Path) -> list[dict[str, Any]]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a JSON object")
    for field, expected in (("repo", REPOSITORY), ("commit", COMMIT), ("tree", TREE)):
        if manifest.get(field) != expected:
            raise ValueError(f"Manifest {field} does not match the pinned source")
    entries = manifest.get("files")
    if not isinstance(entries, list) or len(entries) != FILE_COUNT:
        raise ValueError(f"Manifest must contain exactly {FILE_COUNT} files")
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Invalid manifest file entry")
        name = entry.get("path")
        if not isinstance(name, str) or not name:
            raise ValueError("Invalid manifest file path")
        parts = name.split("/")
        if "\\" in name or any(part in ("", ".", "..") for part in parts):
            raise ValueError(f"Unsafe manifest path: {name!r}")
        if name in seen:
            raise ValueError(f"Duplicate manifest path: {name}")
        seen.add(name)
        if entry.get("type") != "blob" or entry.get("mode") not in ("100644", "100755"):
            raise ValueError(f"Unsupported Git object or file mode: {name}")
        if not re.fullmatch(r"[0-9a-f]{40}", str(entry.get("sha", ""))):
            raise ValueError(f"Invalid blob hash: {name}")
        if type(entry.get("size")) is not int or entry["size"] < 0:
            raise ValueError(f"Invalid byte count: {name}")
    if sum(entry["size"] for entry in entries) != TOTAL_BYTES:
        raise ValueError("Manifest total byte count does not match the pinned source")
    if tree_hash(entries) != TREE:
        raise ValueError("Manifest entries do not reconstruct the pinned Git root tree")
    return entries


def verify(source: Path, entries: list[dict[str, Any]]) -> list[str]:
    errors = []
    if source.is_symlink() or not source.is_dir():
        return [f"Import must be a real directory: {source}"]
    expected = {entry["path"]: entry for entry in entries}
    found: set[str] = set()
    symlink_dirs: list[str] = []
    for directory, dirs, names in os.walk(source, followlinks=False):
        parent = Path(directory)
        for name in list(dirs):
            path = parent / name
            if path.is_symlink():
                relative = path.relative_to(source).as_posix()
                symlink_dirs.append(relative)
                errors.append(f"Symlink directory is not part of the snapshot: {relative}")
                dirs.remove(name)
        for name in names:
            path = parent / name
            relative = path.relative_to(source).as_posix()
            found.add(relative)
            if relative not in expected:
                errors.append(f"Unexpected file: {relative}")
                continue
            entry = expected[relative]
            mode = path.lstat().st_mode
            if not stat.S_ISREG(mode):
                errors.append(f"Expected a regular file: {relative}")
                continue
            content = path.read_bytes()
            if len(content) != entry["size"] or git_hash("blob", content) != entry["sha"]:
                errors.append(f"Content differs from upstream: {relative}")
            if os.name != "nt":
                actual_mode = "100755" if mode & stat.S_IXUSR else "100644"
                if actual_mode != entry["mode"]:
                    errors.append(f"Executable mode differs from upstream: {relative}")
    for missing in sorted(set(expected) - found):
        if not any(missing.startswith(prefix + "/") for prefix in symlink_dirs):
            errors.append(f"Missing file: {missing}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=REPO_ROOT / "platforms" / "librekitchen",
        help="Snapshot directory to check (default: platforms/librekitchen)",
    )
    parser.add_argument(
        "--manifest", type=Path, default=REPO_ROOT / "docs" / "librekitchen-source-manifest.json",
        help="Pinned manifest (its entries must reproduce the hard-coded root tree)",
    )
    args = parser.parse_args()
    try:
        errors = verify(args.root, load_manifest(args.manifest))
    except (OSError, ValueError, TypeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        print(f"Import audit failed with {len(errors)} discrepancy(s).", file=sys.stderr)
        return 1
    print(f"PASS: {FILE_COUNT} LibreKitchen files verified; {TOTAL_BYTES:,} exact bytes.")
    print(f"Source: {REPOSITORY}@{COMMIT}")
    print(f"Git root tree: {TREE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
