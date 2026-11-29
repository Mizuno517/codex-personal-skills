#!/usr/bin/env python3
"""Read-only, catalog-driven comparison of repository and installed skills."""
import hashlib
import os
from pathlib import Path
import re
import stat
import sys


def quoted(value):
    # repr keeps filenames containing newlines or terminal escapes unambiguous.
    return repr(str(value))


def directory(path):
    mode = path.lstat().st_mode
    if not stat.S_ISDIR(mode):
        raise ValueError(f"Expected a real directory (no symlink): {quoted(path)}")
    if not os.access(path, os.R_OK | os.X_OK):
        raise PermissionError(f"Unreadable directory: {quoted(path)}")


def reject_broken_link(path):
    # A dangling symlink is a configuration error, not a missing installation.
    if os.path.lexists(path):
        raise ValueError(f"Broken symlink in path: {quoted(path)}")


def optional_directory(path):
    try:
        directory(path)
        return True
    except FileNotFoundError:
        # exists() hides ENOTDIR/permission errors. Validate the nearest existing
        # ancestor so malformed or inaccessible paths do not look uninstalled.
        ancestor = path.parent
        while True:
            try:
                if not stat.S_ISDIR(ancestor.stat().st_mode):
                    raise ValueError(f"Expected directory ancestor: {quoted(ancestor)}")
                if not os.access(ancestor, os.R_OK | os.X_OK):
                    raise PermissionError(f"Unreadable ancestor: {quoted(ancestor)}")
                return False
            except FileNotFoundError:
                reject_broken_link(ancestor)
                ancestor = ancestor.parent


def within(path, parent):
    # Compare device and inode, not strings, so case-insensitive aliases match.
    for candidate in (path, *path.parents):
        if candidate.exists() and os.path.samefile(candidate, parent):
            return True
    return False


def existing_ancestor(path):
    while not path.exists():
        reject_broken_link(path)
        # Missing components cannot be resolved, so ".." could hide the real target.
        if path.name in ('.', '..'):
            raise ValueError(f"Missing path must not contain . or ..: {quoted(path)}")
        path = path.parent
    return path.resolve(strict=True)


def inventory(root, *, check_executable=False, require_skill=True):
    directory(root)
    result = {}

    def visit(folder):
        directory(folder)
        for path in sorted(folder.iterdir()):
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                raise ValueError(f"Symlinks are not supported: {quoted(path)}")
            if path.name == '.DS_Store':
                continue
            relative = path.relative_to(root).as_posix()
            if stat.S_ISDIR(mode):
                result[relative] = ('directory', None)
                visit(path)
            elif stat.S_ISREG(mode):
                digest = hashlib.sha256()
                with path.open('rb') as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                        digest.update(chunk)
                result[relative] = ('file', digest.digest())
                if check_executable:
                    result[relative] += (mode & 0o111,)
            else:
                raise ValueError(f"Unsupported file type: {quoted(path)}")

    visit(root)
    if require_skill and result.get('SKILL.md', (None,))[0] != 'file':
        raise ValueError(f"Missing regular SKILL.md: {quoted(root)}")
    return result


def differences(before, after):
    for path in sorted(before.keys() | after.keys()):
        if path not in before:
            yield '追加', path
        elif path not in after:
            yield '削除', path
        elif before[path] != after[path]:
            yield '変更', path


def catalog(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError('Catalog must be a regular file, not a symlink')
    names = [line for line in path.read_text().splitlines()
             if line.strip() and not line.lstrip().startswith('#')]
    if not names or any(not re.fullmatch(r'[a-z0-9][a-z0-9-]*', n) for n in names):
        raise ValueError('Empty catalog or invalid skill name')
    if names != sorted(set(names)):
        raise ValueError('Catalog must be sorted and contain no duplicates')
    return names


# Each target maps to the environment variable and default of its home directory.
TARGETS = {
    'codex': ('CODEX_HOME', '.codex'),
    'claude': ('CLAUDE_CONFIG_DIR', '.claude'),
}


def parse_target(args):
    if not args:
        return 'codex'
    if len(args) == 2 and args[0] == '--target' and args[1] in TARGETS:
        return args[1]
    return None


def audit():
    target_name = parse_target(sys.argv[1:])
    if target_name is None:
        print('Usage: audit-local.sh [--target codex|claude]', file=sys.stderr)
        return 2
    variable, default = TARGETS[target_name]
    repo = Path(__file__).resolve().parents[2]
    home = Path(os.environ.get(variable) or Path.home() / default).absolute()
    source = repo / 'skills'
    target = home / 'skills'
    print(f"比較元（正本）: {quoted(source)}")
    print(f"比較先: {quoted(target)}")
    try:
        names = catalog(repo / 'managed-skills.txt')
        directory(source)
        # A missing installation root means all valid source skills are absent.
        if home.is_symlink() or target.is_symlink():
            raise ValueError(f'{variable} and skills must not be symlinks')
        print(f"比較先（実体パス）: {quoted(target.resolve())}")
        optional_directory(home)
        target_exists = optional_directory(target)
        # A missing target cannot contain the source; check its nearest ancestor.
        if (within(existing_ancestor(target), source)
                or (target_exists and within(source.resolve(), target))):
            raise ValueError('Repository and installation directories must not overlap')
        # List unmanaged entries only; never inspect their contents or follow links.
        unmanaged = sorted(p.name for p in target.iterdir()
                           if p.name not in names and p.name != '.DS_Store') if target_exists else []
    except (OSError, ValueError, RuntimeError) as error:
        print(f"エラー: {error}", file=sys.stderr)
        return 2

    counts = dict.fromkeys(('一致', '差異あり', '未インストール', 'エラー'), 0)
    for name in names:
        try:
            original = inventory(source / name)
            installed_path = target / name
            # lexists detects broken links so they cannot be mistaken for absence.
            if not os.path.lexists(installed_path):
                status = '未インストール'
                changes = []
            else:
                installed = inventory(installed_path)
                changes = list(differences(original, installed))
                status = '差異あり' if changes else '一致'
            counts[status] += 1
            print(f"{status}: {name}")
            for change, path in changes:
                print(f"  {change}: {quoted(path)}")
        except (OSError, ValueError) as error:
            counts['エラー'] += 1
            print(f"エラー: {name}: {error}")
    print('管理対象外（名前のみ）:')
    for name in unmanaged:
        print(f"  {quoted(name)}")
    print('集計: ' + ', '.join(f'{key}={value}' for key, value in counts.items()))
    if counts['エラー']:
        return 2
    return 1 if counts['差異あり'] or counts['未インストール'] else 0


if __name__ == '__main__':
    sys.exit(audit())
