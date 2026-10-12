#!/usr/bin/env python3
"""Read or record verified ingestion state. Requires only Python 3.8+ stdlib."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile


STATE_PATH = "KnowledgeBase/ingest-state.json"


def checked_path(vault, value, prefix):
    path = PurePosixPath(value)
    if (path.is_absolute() or ".." in path.parts or str(path) != value
            or not value.startswith(prefix + "/")):
        raise ValueError("expected canonical Vault-relative path under " + prefix)
    resolved = (vault / value).resolve()
    try:
        resolved.relative_to((vault / prefix).resolve())
        resolved.relative_to(vault)
    except ValueError:
        raise ValueError("path escapes Vault or expected directory: " + value)
    return resolved


def digest(path):
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def load_state(vault):
    path = checked_path(vault, STATE_PATH, "KnowledgeBase")
    if not path.exists():
        return {"version": 1, "sources": {}}
    state = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(state, dict) or state.get("version") != 1
            or not isinstance(state.get("sources"), dict)):
        raise ValueError("unsupported or malformed ingestion state")
    for source, record in state["sources"].items():
        checked_path(vault, source, "KnowledgeBase/raw")
        if (not isinstance(record, dict)
                or not re.fullmatch(r"[0-9a-f]{64}", str(record.get("sha256", "")))
                or record.get("status") not in ("complete", "partial")
                or not isinstance(record.get("targets"), list)
                or not isinstance(record.get("remaining"), str)):
            raise ValueError("malformed source record: " + source)
        for target in record["targets"]:
            if not isinstance(target, str):
                raise ValueError("target must be a path string")
            checked_path(vault, target, "KnowledgeBase/wiki")
        if record["status"] == "complete":
            if not record["targets"] or record["remaining"]:
                raise ValueError("complete record needs targets and no remaining work")
        elif not record["remaining"].strip():
            raise ValueError("partial record needs remaining work")
    return state


def inspect(vault, state, source):
    sha256 = digest(checked_path(vault, source, "KnowledgeBase/raw"))
    record = state["sources"].get(source)
    missing = []
    if record:
        missing = [target for target in record["targets"]
                   if not checked_path(vault, target, "KnowledgeBase/wiki").is_file()]
    if record is None:
        action = "review-existing"
    elif record["sha256"] != sha256:
        action = "review-changed"
    elif missing:
        action = "review-missing-targets"
    elif record["status"] == "partial":
        action = "resume"
    else:
        action = "skip"
    return {"source": source, "sha256": sha256, "action": action,
            "record": record, "missing_targets": missing}


def save_state(vault, state):
    path = checked_path(vault, STATE_PATH, "KnowledgeBase")
    payload = json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == payload:
        return False
    # Same-directory replacement leaves the previous JSON intact on write failure.
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                         dir=str(path.parent), delete=False) as stream:
            temp_path = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(str(temp_path), str(path))
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", required=True, type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    status = commands.add_parser("status", help="read-only content comparison")
    status.add_argument("source")
    record = commands.add_parser("record", help="record only inspected/verified results")
    record.add_argument("source")
    record.add_argument("--sha256", required=True, help="hash captured before ingestion")
    record.add_argument("--status", choices=("complete", "partial"), required=True)
    record.add_argument("--target", action="append", default=[])
    record.add_argument("--remaining", default="")
    record.add_argument("--verified", action="store_true",
                        help="attest wiki, sources, index and log were checked")
    args = parser.parse_args()
    try:
        vault = args.vault.resolve(strict=True)
        state = load_state(vault)
        result = inspect(vault, state, args.source)
        if args.command == "record":
            if args.sha256 != result["sha256"]:
                raise ValueError("source changed since inspection; recheck before recording")
            targets = sorted(set(args.target))
            for target in targets:
                if not checked_path(vault, target, "KnowledgeBase/wiki").is_file():
                    raise ValueError("target does not exist: " + target)
            if args.status == "complete":
                if not args.verified or not targets or args.remaining:
                    raise ValueError("complete requires --verified, targets and no remaining work")
                for name in ("index.md", "log.md"):
                    if not checked_path(vault, "KnowledgeBase/wiki/" + name,
                                        "KnowledgeBase/wiki").is_file():
                        raise ValueError("complete requires wiki/" + name)
            elif not args.remaining.strip():
                raise ValueError("partial requires --remaining")
            state["sources"][args.source] = {
                "sha256": args.sha256, "targets": targets,
                "status": args.status, "remaining": args.remaining,
            }
            result = {"source": args.source, "written": save_state(vault, state)}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, "error: " + str(error) + "\n")


if __name__ == "__main__":
    main()
