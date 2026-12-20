#!/usr/bin/env python3
"""Plan and install managed skills using a recoverable replacement per skill."""
from difflib import unified_diff
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys

from audit_local import (TARGETS, catalog, differences, directory, existing_ancestor,
                         inventory, optional_directory, quoted, within)


TRANSACTION = '.codex-skills-install'
USAGE = 'Usage: install.sh [--target codex|claude] [--dry-run] [managed-skill-name]'


class UsageError(ValueError):
    pass


def parse_args(args):
    # Parse by hand: argparse accepts "--target=claude" and abbreviations, and
    # exits with status 2, while install.sh reports every error with status 1.
    target, dry_run, skill = None, False, None
    rest = list(args)
    while rest:
        arg = rest.pop(0)
        if arg == '--target' and target is None and rest and rest[0] in TARGETS:
            target = rest.pop(0)
        elif arg == '--dry-run' and not dry_run:
            dry_run = True
        elif arg.startswith('-') or skill is not None:
            raise UsageError(USAGE)
        else:
            skill = arg
    return target or 'codex', dry_run, skill


def destination(repo, target_name):
    variable, default = TARGETS[target_name]
    home = Path(os.environ.get(variable) or Path.home() / default).absolute()
    target = home / 'skills'
    optional_directory(home)
    target_exists = optional_directory(target)
    # Check before resolving: a missing component followed by ".." could hide
    # the real target, and a missing root can only overlap through its ancestor.
    if (within(existing_ancestor(target), repo)
            or (target_exists and within(repo, target.resolve()))):
        raise ValueError('Repository and installation directories must not overlap')
    resolved = target.resolve()
    if any(part.casefold() == '.system' for part in resolved.parts):
        raise ValueError('Cannot install inside a .system directory')
    return resolved


def snapshot(path, *, source=False):
    if source or os.path.lexists(path):
        return inventory(path, check_executable=True, require_skill=source)
    return None


def text_lines(root, relative, entries):
    if entries.get(relative, (None,))[0] != 'file':
        return []
    data = (root / relative).read_bytes()
    try:
        value = data.decode('utf-8')
    except UnicodeDecodeError:
        return None
    if any(not char.isprintable() and char not in '\n\r\t' for char in value):
        return None
    return value.splitlines(keepends=True)


def show_plan(source, target, before, after, detail):
    changes = list(differences(before or {}, after))
    print(f"{source.name}: {len(changes)} 件の変更" if changes else f"{source.name}: 一致")
    for action, relative in changes:
        print(f"  {action}: {quoted(relative)}")
        if detail:
            old = text_lines(target, relative, before or {})
            new = text_lines(source, relative, after)
            if old is not None or new is not None:
                for line in unified_diff(old or [], new or [], quoted('local/' + relative),
                                         quoted('repo/' + relative)):
                    # Preserve visible whitespace and distinguish a missing final newline.
                    print(line.rstrip('\n').replace('\r', r'\r'))
                    if line[:1] in (' ', '+', '-') and not line.endswith('\n'):
                        print(r'\ No newline at end of file')


def replace(source, target, work, before, after, results):
    candidate = work / 'candidate'
    backup = work / 'backup'
    publishing = False
    try:
        shutil.copytree(source, candidate, symlinks=True, ignore=shutil.ignore_patterns('.DS_Store'))
        if snapshot(candidate, source=True) != after:
            raise ValueError('Copied candidate differs from the validated source')
        if snapshot(source, source=True) != after or snapshot(target) != before:
            raise ValueError('Source or installation changed after planning')
        if before is not None:
            target.rename(backup)
            if snapshot(backup) != before:
                raise ValueError('Installation changed before it was moved to backup')
        if os.path.lexists(target):
            raise ValueError('Installation appeared during replacement')
        publishing = True
        candidate.rename(target)
        if snapshot(target, source=True) != after or snapshot(source, source=True) != after:
            raise ValueError('Installed skill differs from the source')
    except (OSError, ValueError, RuntimeError, KeyboardInterrupt) as error:
        print(f'失敗: {source.name}: {error}', file=sys.stderr)
        if publishing and not os.path.lexists(candidate):
            target.rename(work / 'rejected')
        if os.path.lexists(backup):
            if os.path.lexists(target):
                raise ValueError(f'Cannot restore over an unexpected path: {quoted(target)}')
            backup.rename(target)
            results[source.name] = '復元済み'
        else:
            results[source.name] = '失敗'
        return False
    (work / 'verified').touch(exist_ok=False)
    results[source.name] = '反映済み'
    return True


def stop_on_signal(signum, _frame):
    raise KeyboardInterrupt(signal.Signals(signum).name)


def run(args):
    target_name, dry_run, skill = parse_args(args)
    repo = Path(__file__).resolve().parents[2]
    source = repo / 'skills'
    directory(source)
    names = catalog(repo / 'managed-skills.txt')
    if skill is not None:
        if skill not in names:
            raise ValueError(f'Not a managed skill: {quoted(skill)}')
        names = [skill]
    target = destination(repo, target_name)
    transaction = target / TRANSACTION
    if os.path.lexists(transaction):
        raise ValueError(f'Installation active or recovery required: {quoted(transaction)}')
    print(f'反映先: {quoted(target)}', flush=True)
    plans = {}
    for name in names:
        after = snapshot(source / name, source=True)
        before = snapshot(target / name)
        show_plan(source / name, target / name, before, after, dry_run)
        plans[name] = (before, after)
    if dry_run:
        return 0

    sys.stdout.flush()
    # Validate the repository before writing to the target. Candidate inventory
    # must match the exact source snapshot taken before validation.
    if subprocess.run([repo / 'scripts/validate.sh']).returncode:
        return 1
    results = dict.fromkeys(names, '未処理')
    locked = False
    try:
        if any(before != after for before, after in plans.values()):
            target.mkdir(parents=True, exist_ok=True)
            directory(target)
            transaction.mkdir(mode=0o700)
            locked = True
        for name, (before, after) in plans.items():
            results[name] = '失敗'
            if snapshot(source / name, source=True) != after or snapshot(target / name) != before:
                raise ValueError(f'Source or installation changed after planning: {name}')
            if before == after:
                results[name] = '一致'
                continue
            work = transaction / name
            work.mkdir()
            success = replace(source / name, target / name, work, before, after, results)
            if success:
                backup = work / 'backup'
                if os.path.lexists(backup):
                    shutil.rmtree(backup)
                (work / 'verified').unlink()
                work.rmdir()
            else:
                shutil.rmtree(work)
            if not success:
                return 1
        return 0
    finally:
        # An incomplete rollback or interrupted cleanup leaves the lock and
        # recovery files in place. A later run must not overwrite them.
        if locked:
            if any(transaction.iterdir()):
                print(f'復旧を確認してください: {quoted(transaction)}', file=sys.stderr)
            else:
                transaction.rmdir()
        for name, result in results.items():
            print(f'{result}: {name}')


def main():
    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, stop_on_signal)
    try:
        return run(sys.argv[1:])
    except UsageError as error:
        print(error, file=sys.stderr)
        return 1
    except (OSError, ValueError, RuntimeError, KeyboardInterrupt) as error:
        print(f'エラー: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
