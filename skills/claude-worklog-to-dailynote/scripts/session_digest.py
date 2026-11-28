#!/usr/bin/env python3
"""Summarize local Claude Code sessions that have activity on one local date.

Read-only. Prints a compact digest (prompts, assistant text, tool calls,
errors) with timestamps so that the worklog skill can decide what to record
without loading whole transcripts. Works with the Python 3.8 standard library.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

TEXT_LIMIT = 300


def parse_offset(value):
    match = re.fullmatch(r"([+-])(\d{2}):?(\d{2})", value)
    if not match:
        raise argparse.ArgumentTypeError("use +HH:MM or -HH:MM")
    sign = 1 if match.group(1) == "+" else -1
    delta = dt.timedelta(hours=int(match.group(2)), minutes=int(match.group(3)))
    return dt.timezone(sign * delta)


def resolve_tz(args):
    if args.tz:
        try:
            from zoneinfo import ZoneInfo  # Python 3.9+
        except ImportError:
            sys.exit("ERROR: --tz needs Python 3.9+ (zoneinfo). Use --utc-offset instead.")
        return ZoneInfo(args.tz)
    if args.utc_offset:
        return args.utc_offset
    sys.exit("ERROR: give --tz or --utc-offset; the host local zone is not assumed.")


def parse_ts(value):
    if not isinstance(value, str):
        return None
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def clip(text, limit=TEXT_LIMIT):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit] + f"…(+{len(text) - limit} chars)"


def projects_root(args):
    if args.projects_dir:
        return args.projects_dir
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    return os.path.join(config, "projects")


def tool_summary(block):
    name = block.get("name", "?")
    data = block.get("input") or {}
    if name == "Bash":
        detail = data.get("description") or data.get("command", "")
    elif name in ("Edit", "Write", "Read", "NotebookEdit"):
        detail = data.get("file_path", "")
    else:
        detail = data.get("description") or data.get("title") or ""
    return f"{name}: {clip(detail, 160)}" if detail else name


def digest_file(path, start, end, tz):
    session = {"file": path, "id": os.path.splitext(os.path.basename(path))[0],
               "titles": [], "cwd": set(), "branches": set(), "events": [],
               "first": None, "last": None, "outside": 0, "bad_lines": 0,
               "copied": {}}
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                record = json.loads(line)
            except ValueError:
                session["bad_lines"] += 1
                continue
            kind = record.get("type")
            if kind == "custom-title" and record.get("customTitle"):
                session["titles"].append(record["customTitle"])
                continue
            if kind not in ("user", "assistant", "system"):
                continue
            if record.get("isSidechain"):
                continue
            stamp = parse_ts(record.get("timestamp"))
            if stamp is None:
                continue
            if not (start <= stamp < end):
                session["outside"] += 1
                continue
            origin = record.get("sessionId")
            if origin and origin != session["id"]:  # copied from a forked parent
                session["copied"][origin] = session["copied"].get(origin, 0) + 1
                continue
            session["first"] = session["first"] or stamp
            session["last"] = stamp
            if record.get("cwd"):
                session["cwd"].add(record["cwd"])
            if record.get("gitBranch"):
                session["branches"].add(record["gitBranch"])
            local = stamp.astimezone(tz).strftime("%H:%M:%S")
            for event in events_of(record, kind):
                session["events"].append((local, event))
    return session


def events_of(record, kind):
    if kind == "system":
        subtype = record.get("subtype")
        if subtype == "compact_boundary":
            yield "[compact] conversation was compacted here"
        return
    message = record.get("message") or {}
    content = message.get("content")
    if kind == "user":
        if record.get("isCompactSummary"):
            yield "[compact-summary] " + clip(content if isinstance(content, str) else "", 200)
            return
        if record.get("isMeta"):
            return
        if isinstance(content, str):
            yield "USER: " + clip(content)
            return
        for block in content or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text":
                yield "USER: " + clip(block.get("text", ""))
            elif block.get("type") == "tool_result" and block.get("is_error"):
                body = block.get("content")
                if isinstance(body, list):
                    body = " ".join(b.get("text", "") for b in body if isinstance(b, dict))
                yield "TOOL-ERROR: " + clip(body or "", 200)
        return
    for block in content or []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text" and block.get("text", "").strip():
            yield "CLAUDE: " + clip(block["text"])
        elif block.get("type") == "tool_use":
            yield "TOOL: " + tool_summary(block)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True, help="local date YYYY-MM-DD")
    parser.add_argument("--tz", help="IANA zone, e.g. Asia/Tokyo (Python 3.9+)")
    parser.add_argument("--utc-offset", type=parse_offset, help="fixed offset, e.g. +09:00")
    parser.add_argument("--session", action="append", default=[],
                        help="session id (file name without .jsonl); repeatable")
    parser.add_argument("--projects-dir", help="default: $CLAUDE_CONFIG_DIR/projects or ~/.claude/projects")
    parser.add_argument("--list", action="store_true", help="print one line per session only")
    args = parser.parse_args()

    tz = resolve_tz(args)
    try:
        day = dt.date.fromisoformat(args.date)
    except ValueError:
        sys.exit("ERROR: --date must be YYYY-MM-DD")
    start = dt.datetime(day.year, day.month, day.day, tzinfo=tz)
    end = start + dt.timedelta(days=1)
    if args.tz:  # recompute with the zone's own offset at the next midnight
        nxt = day + dt.timedelta(days=1)
        end = dt.datetime(nxt.year, nxt.month, nxt.day, tzinfo=tz)

    root = projects_root(args)
    if not os.path.isdir(root):
        sys.exit(f"ERROR: projects directory not found: {root}")
    files = sorted(glob.glob(os.path.join(root, "*", "*.jsonl")))
    missing = set()
    if args.session:
        wanted = set(args.session)
        files = [f for f in files if os.path.splitext(os.path.basename(f))[0] in wanted]
        missing = wanted - {os.path.splitext(os.path.basename(f))[0] for f in files}
        for session_id in sorted(missing):
            print(f"NOT FOUND: session {session_id}")
    if not args.session:  # skip files untouched since before the day began
        files = [f for f in files if dt.datetime.fromtimestamp(os.path.getmtime(f), dt.timezone.utc) >= start]

    print(f"range: {start.isoformat()} <= t < {end.isoformat()}  root: {root}")
    found = 0
    for path in files:
        try:
            session = digest_file(path, start, end, tz)
        except OSError as error:
            print(f"UNREADABLE: {path}: {error}")
            continue
        if session["first"] is None:
            if session["copied"]:
                origins = ", ".join(sorted(session["copied"]))
                print(f"\n(copy only) {session['id']}: no own records on the date; copied from {origins}")
            continue
        found += 1
        title = session["titles"][-1] if session["titles"] else "(no title)"
        span = f"{session['first'].astimezone(tz):%H:%M}-{session['last'].astimezone(tz):%H:%M}"
        print(f"\n## {session['id']}  {span}  {title}")
        print(f"cwd: {', '.join(sorted(session['cwd']))}  branch: {', '.join(sorted(session['branches']))}")
        notes = []
        if session["outside"]:
            notes.append(f"{session['outside']} records outside the date")
        for origin, count in sorted(session["copied"].items()):
            notes.append(f"skipped {count} records copied from session {origin}")
        if session["bad_lines"]:
            notes.append(f"{session['bad_lines']} unreadable lines")
        if notes:
            print("note: " + "; ".join(notes))
        if args.list:
            continue
        for local, event in session["events"]:
            print(f"  {local} {event}")
    print(f"\nsessions with activity on {args.date}: {found} (of {len(files)} files scanned)")
    if args.session and missing:
        sys.exit(2)


if __name__ == "__main__":
    main()
