#!/usr/bin/env python3
"""Run commands only in disposable repositories and fake local installations."""
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'


class LocalSkillWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='skill workflow ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / 'repo with spaces'
        self.home = self.root / 'fake home'
        self.local = self.home / '.codex'
        self.repo.mkdir()
        shutil.copytree(SCRIPTS, self.repo / 'scripts')
        (self.repo / 'managed-skills.txt').write_text('alpha\nbeta\n')
        for base in (self.repo, self.local):
            for name in ('alpha', 'beta'):
                path = base / 'skills' / name
                path.mkdir(parents=True)
                (path / 'SKILL.md').write_text(
                    f'---\nname: {name}\ndescription: Fixture skill\n---\n# {name}\n')
        self.env = dict(os.environ, HOME=str(self.home), CODEX_HOME=str(self.local))
        # Keep the caller's Claude Code configuration out of every test.
        self.env.pop('CLAUDE_CONFIG_DIR', None)

    def run_command(self, script, *args, expected=0, env=None):
        result = subprocess.run(
            [str(self.repo / 'scripts' / script), *args], cwd=self.root,
            env=self.env if env is None else env, capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def snapshot(self, base=None):
        result = {}
        for path in (base or self.root).rglob('*'):
            metadata = path.lstat()
            if stat.S_ISLNK(metadata.st_mode):
                value = ('symlink', os.readlink(path))
            elif stat.S_ISREG(metadata.st_mode):
                value = (path.read_bytes(), metadata.st_mode, metadata.st_mtime_ns)
            else:
                value = ('directory or special', metadata.st_mode)
            result[str(path.relative_to(base or self.root))] = value
        return result

    def local_file(self, name='extra.md'):
        return self.local / 'skills/alpha' / name

    def test_install_preview_and_selected_replacement(self):
        source = self.repo / 'skills/alpha'
        self.local_file('SKILL.md').write_text('# alpha\nlocal only\n')
        self.local_file().write_text('obsolete\n')
        (source / 'new.md').write_text('new\n')
        before = self.snapshot()
        output = self.run_command('install.sh', '--dry-run', 'alpha').stdout
        self.assertIn('-local only', output)
        self.assertIn("削除: 'extra.md'", output)
        self.assertIn("追加: 'new.md'", output)
        self.assertEqual(self.snapshot(), before)
        self.run_command('install.sh', 'alpha')
        self.assertEqual(self.local_file('SKILL.md').read_bytes(), (source / 'SKILL.md').read_bytes())
        self.assertFalse(self.local_file().exists())
        self.assertEqual(self.local_file('new.md').read_text(), 'new\n')
        after = self.snapshot()
        self.run_command('install.sh', 'alpha')
        self.assertEqual(self.snapshot(), after)

    def test_install_missing_root_executable_permissions_and_unmanaged(self):
        home = self.root / 'new codex home'
        env = dict(self.env, CODEX_HOME=str(home))
        script = self.repo / 'skills/alpha/tool'
        script.write_text('tool')
        script.chmod(0o755)
        self.run_command('install.sh', '--dry-run', env=env)
        self.assertFalse(home.exists())
        (home / 'skills/.system').mkdir(parents=True)
        self.run_command('install.sh', env=env)
        installed_tool = home / 'skills/alpha/tool'
        self.assertEqual(installed_tool.stat().st_mode & 0o111, 0o111)
        self.assertTrue((home / 'skills/beta/SKILL.md').is_file())
        self.assertTrue((home / 'skills/.system').is_dir())

    def test_install_rejects_unsafe_paths_and_active_transaction(self):
        self.run_command('install.sh', '../alpha', expected=1)
        self.run_command('install.sh', env=dict(self.env, CODEX_HOME=str(self.repo)), expected=1)
        self.local_file().symlink_to(self.repo / 'skills/alpha/SKILL.md')
        self.run_command('install.sh', 'alpha', expected=1)
        self.local_file().unlink()
        lock = self.local / 'skills/.codex-skills-install'
        lock.mkdir()
        before = self.snapshot()
        self.run_command('install.sh', expected=1)
        self.assertEqual(self.snapshot(), before)

    def test_install_failure_preserves_existing_skill(self):
        for stage, fault in {
            'copy': """
def copy(*args, **kwargs):
    args[1].mkdir()
    raise OSError('injected copy failure')
installer.shutil.copytree = copy
""",
            'concurrent': """
original = installer.shutil.copytree
def copy(*args, **kwargs):
    import subprocess
    competing = subprocess.run([destination.parents[2] / 'repo with spaces/scripts/install.sh'],
                               capture_output=True, text=True)
    assert competing.returncode == 1 and 'recovery required' in competing.stderr
    raise OSError('stop after checking competing process')
installer.shutil.copytree = copy
""",
            'candidate': """
original = installer.shutil.copytree
def copy(*args, **kwargs):
    original(*args, **kwargs)
    (args[1] / 'SKILL.md').write_text('corrupt candidate')
installer.shutil.copytree = copy
""",
            'rename': """
original = Path.rename
def rename(path, target):
    if path.name == 'candidate':
        raise OSError('injected rename failure')
    return original(path, target)
Path.rename = rename
""",
            'verify': """
original = installer.snapshot
def snapshot(path, **kwargs):
    if path.name == 'alpha' and kwargs.get('source') and path.parent == destination:
        raise OSError('injected verification failure')
    return original(path, **kwargs)
installer.snapshot = snapshot
""",
        }.items():
            with self.subTest(stage=stage):
                self.local_file().write_text('original\n')
                before = self.snapshot()
                setup = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
destination = Path(sys.argv.pop(1)).resolve()
import install_skills as installer
"""
                result = subprocess.run(
                    ['python3', '-B', '-c', setup + fault + '\nsys.exit(installer.main())',
                     str(self.repo / 'scripts/lib'), str(self.local / 'skills')],
                    env=self.env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn('未処理: beta', result.stdout)
                if stage in ('rename', 'verify'):
                    self.assertIn('復元済み: alpha', result.stdout)
                self.assertEqual(self.snapshot(), before)

    def test_install_batch_keeps_previous_skill_on_interrupt(self):
        (self.repo / 'managed-skills.txt').write_text('alpha\nbeta\ngamma\n')
        gamma = self.repo / 'skills/gamma'
        gamma.mkdir()
        (gamma / 'SKILL.md').write_text('---\nname: gamma\ndescription: Fixture\n---\n')
        self.local_file().write_text('remove after successful alpha\n')
        beta = self.local / 'skills/beta/SKILL.md'
        beta.write_text('preserve beta\n')
        script = """
import os
from pathlib import Path
import signal
import sys
sys.path.insert(0, sys.argv.pop(1))
import install_skills as installer

original = Path.rename
def rename(path, target):
    renamed = original(path, target)
    if path.name == 'candidate' and target.name == 'beta':
        os.kill(os.getpid(), signal.SIGTERM)
    return renamed
Path.rename = rename
sys.exit(installer.main())
"""
        result = subprocess.run(
            ['python3', '-B', '-c', script, str(self.repo / 'scripts/lib')],
            env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('反映済み: alpha', result.stdout)
        self.assertIn('復元済み: beta', result.stdout)
        self.assertIn('未処理: gamma', result.stdout)
        self.assertFalse(self.local_file().exists())
        self.assertEqual(beta.read_text(), 'preserve beta\n')
        self.assertFalse((self.local / 'skills/gamma').exists())
        self.assertFalse((self.local / 'skills/.codex-skills-install').exists())

    def test_install_forced_exit_leaves_original_in_backup(self):
        self.local_file().write_text('preserve original\n')
        script = """
import os
from pathlib import Path
import sys
sys.path.insert(0, sys.argv.pop(1))
import install_skills as installer

original = Path.rename
def rename(path, target):
    renamed = original(path, target)
    if target.name == 'backup':
        os._exit(77)
    return renamed
Path.rename = rename
sys.exit(installer.main())
"""
        result = subprocess.run(
            ['python3', '-B', '-c', script, str(self.repo / 'scripts/lib'), 'alpha'],
            env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 77, result.stdout + result.stderr)
        transaction = self.local / 'skills/.codex-skills-install'
        backup = transaction / 'alpha/backup'
        self.assertEqual((backup / 'extra.md').read_text(), 'preserve original\n')
        before = self.snapshot()
        self.run_command('install.sh', 'alpha', expected=1)
        self.assertEqual(self.snapshot(), before)
        backup.rename(self.local / 'skills/alpha')
        shutil.rmtree(transaction)
        self.assertEqual(self.local_file().read_text(), 'preserve original\n')

    def test_diff_equal_changed_and_read_only(self):
        before = self.snapshot()
        self.run_command('diff-local.sh', 'alpha')
        self.assertEqual(self.snapshot(), before)
        self.local_file().write_text('new local content\n')
        before = self.snapshot()
        result = self.run_command('diff-local.sh', 'alpha', expected=1)
        self.assertIn('extra.md', result.stdout)
        self.assertEqual(self.snapshot(), before)

    def test_diff_direction(self):
        (self.repo / 'skills/alpha/shared.md').write_text('repository\n')
        self.local_file('shared.md').write_text('local\n')
        result = self.run_command('diff-local.sh', 'alpha', expected=1)
        self.assertIn('-repository', result.stdout)
        self.assertIn('+local', result.stdout)

    def test_import_replaces_only_selected_skill_and_is_idempotent(self):
        (self.repo / 'skills/alpha/obsolete.md').write_text('remove me')
        self.local_file().write_text('new local content\n')
        (self.local / 'skills/beta/extra.md').write_text('do not import')
        (self.repo / 'unrelated.txt').write_text('user change')
        before = self.snapshot()
        self.run_command('import-local.sh', 'alpha')
        self.assertFalse((self.repo / 'skills/alpha/obsolete.md').exists())
        self.assertEqual((self.repo / 'skills/alpha/extra.md').read_text(), 'new local content\n')
        after = self.snapshot()
        prefix = str(self.repo.relative_to(self.root) / 'skills/alpha') + '/'
        self.assertEqual({k: v for k, v in before.items() if not k.startswith(prefix)},
                         {k: v for k, v in after.items() if not k.startswith(prefix)})
        self.assertFalse(list(self.repo.glob('.skill-import.*')))
        self.run_command('import-local.sh', 'alpha')
        self.assertEqual(self.snapshot(), after)

    def test_ds_store_is_ignored_and_never_imported(self):
        self.local_file('.DS_Store').write_bytes(b'junk')
        self.run_command('diff-local.sh', 'alpha')
        self.local_file().write_text('import me')
        self.run_command('import-local.sh', 'alpha')
        self.assertFalse((self.repo / 'skills/alpha/.DS_Store').exists())
        self.assertTrue(self.local_file('.DS_Store').exists())

    def test_home_fallback_and_codex_home_override(self):
        env = dict(self.env)
        del env['CODEX_HOME']
        self.run_command('diff-local.sh', 'alpha', env=env)
        self.local_file().write_text('home fallback')
        self.run_command('import-local.sh', 'alpha', env=env)
        override = self.root / 'another codex home'
        shutil.copytree(self.local, override)
        (override / 'skills/alpha/extra.md').write_text('override')
        env['CODEX_HOME'] = str(override)
        self.run_command('import-local.sh', 'alpha', env=env)
        self.assertEqual((self.repo / 'skills/alpha/extra.md').read_text(), 'override')
        self.assertEqual(self.local_file().read_text(), 'home fallback')

    def test_invalid_arguments_do_not_modify_files(self):
        before = self.snapshot()
        for script in ('diff-local.sh', 'import-local.sh'):
            for args in ((), ('alpha', 'beta'), ('unknown',), ('../alpha',), ('.system',), ('--all',)):
                self.run_command(script, *args, expected=2)
        self.assertEqual(self.snapshot(), before)

    def test_missing_local_skill_or_definition_is_an_error(self):
        shutil.rmtree(self.local / 'skills/alpha')
        before = self.snapshot()
        for script in ('diff-local.sh', 'import-local.sh'):
            self.run_command(script, 'alpha', expected=2)
        self.assertEqual(self.snapshot(), before)
        (self.local / 'skills/alpha').mkdir()
        for script in ('diff-local.sh', 'import-local.sh'):
            self.run_command(script, 'alpha', expected=2)

    def test_same_source_and_target_is_rejected(self):
        env = dict(self.env, CODEX_HOME=str(self.repo))
        before = self.snapshot()
        for script in ('diff-local.sh', 'import-local.sh'):
            self.run_command(script, 'alpha', expected=2, env=env)
        self.assertEqual(self.snapshot(), before)

    def test_symlink_roots_nested_and_broken_links_are_rejected(self):
        source = self.local / 'skills/alpha'
        shutil.rmtree(source)
        source.symlink_to(self.repo / 'skills/alpha', target_is_directory=True)
        for script in ('diff-local.sh', 'import-local.sh'):
            self.run_command(script, 'alpha', expected=2)
        source.unlink()
        shutil.copytree(self.repo / 'skills/alpha', source)
        for base in (source, self.repo / 'skills/alpha'):
            link = base / 'linked.md'
            link.symlink_to(self.root / 'nonexistent')
            for script in ('diff-local.sh', 'import-local.sh'):
                self.run_command(script, 'alpha', expected=2)
            link.unlink()

    def test_invalid_candidate_preserves_original(self):
        for content in ('not frontmatter', '---\nname: beta\ndescription: wrong name\n---\n'):
            self.local_file('SKILL.md').write_text(content)
            before = self.snapshot()
            self.run_command('import-local.sh', 'alpha', expected=1)
            self.assertEqual(self.snapshot(), before)
            self.assertFalse(list(self.repo.glob('.skill-import.*')))

    def test_non_executable_candidate_script_is_rejected(self):
        folder = self.local / 'skills/alpha/scripts'
        folder.mkdir()
        script = folder / 'example.sh'
        script.write_text('#!/bin/bash\necho example\n')
        script.chmod(0o644)
        before = self.snapshot()
        self.run_command('import-local.sh', 'alpha', expected=1)
        self.assertEqual(self.snapshot(), before)

    def test_overlapping_directories_are_rejected(self):
        nested_home = self.repo / 'skills/alpha/nested'
        shutil.copytree(self.local / 'skills/alpha', nested_home / 'skills/alpha')
        env = dict(self.env, CODEX_HOME=str(nested_home))
        before = self.snapshot()
        for script in ('diff-local.sh', 'import-local.sh'):
            self.run_command(script, 'alpha', expected=2, env=env)
        self.assertEqual(self.snapshot(), before)

    def test_failed_copy_preserves_original(self):
        self.local_file().write_text('changed')
        bin_dir = self.root / 'bin'
        bin_dir.mkdir()
        wrapper = bin_dir / 'cp'
        wrapper.write_text('#!/bin/bash\nexit 1\n')
        wrapper.chmod(0o755)
        env = dict(self.env, PATH=str(bin_dir) + os.pathsep + self.env['PATH'])
        before = self.snapshot()
        self.run_command('import-local.sh', 'alpha', expected=1, env=env)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(list(self.repo.glob('.skill-import.*')))

    def test_failed_replacement_restores_original(self):
        self.local_file().write_text('changed')
        bin_dir = self.root / 'bin'
        bin_dir.mkdir()
        wrapper = bin_dir / 'mv'
        wrapper.write_text('#!/bin/bash\ncase "$1" in\n  *.skill-import.*/skills/alpha) exit 1 ;;\nesac\nexec "$REAL_MV" "$@"\n')
        wrapper.chmod(0o755)
        env = dict(self.env, PATH=str(bin_dir) + os.pathsep + self.env['PATH'], REAL_MV=shutil.which('mv'))
        before = self.snapshot()
        self.run_command('import-local.sh', 'alpha', expected=1, env=env)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(list(self.repo.glob('.skill-import.*')))

    def test_legacy_commands_fail_without_file_or_git_operations(self):
        before = self.snapshot()
        for script in ('sync-from-local.sh', 'push-local-skills.sh'):
            for args in ((), ('alpha',), ('--force-import',)):
                result = self.run_command(script, *args, expected=1)
                self.assertIn('Removed:', result.stderr)
        self.assertEqual(self.snapshot(), before)

    def audit(self, expected=0, env=None):
        before = self.snapshot()
        result = self.run_command('audit-local.sh', expected=expected, env=env)
        self.assertEqual(self.snapshot(), before)
        return result.stdout + result.stderr

    def test_audit_equal_and_home_selection(self):
        output = self.audit()
        self.assertIn('一致=2', output)
        self.assertIn(str(self.repo / 'skills'), output)
        self.assertIn(str(self.local / 'skills'), output)
        env = dict(self.env)
        del env['CODEX_HOME']
        self.audit(env=env)
        self.audit(env=dict(self.env, CODEX_HOME=''))
        override = self.root / 'override home'
        shutil.copytree(self.local, override)
        (override / 'skills/alpha/SKILL.md').write_text('different')
        self.assertIn('差異あり: alpha', self.audit(1, dict(self.env, CODEX_HOME=str(override))))

    def test_audit_changes_direction_binary_and_special_names(self):
        (self.repo / 'skills/alpha/deleted.md').write_text('original only')
        self.local_file('added.md').write_text('local only')
        (self.repo / 'skills/alpha/data.bin').write_bytes(b'\x00old')
        self.local_file('data.bin').write_bytes(b'\x00new')
        self.local_file('line\nbreak.md').write_text('special filename')
        output = self.audit(1)
        for expected in ("削除: 'deleted.md'", "追加: 'added.md'", "変更: 'data.bin'",
                         "追加: 'line\\nbreak.md'", '一致: beta', '差異あり=1'):
            self.assertIn(expected, output)
        self.assertNotIn('\x00', output)

    def test_audit_mtime_permissions_and_ds_store_do_not_change_content(self):
        path = self.local_file('SKILL.md')
        os.utime(path, (1, 1))
        path.chmod(0o600)
        self.local_file('.DS_Store').write_text('ignored')
        self.audit()

    def test_audit_missing_skill_and_missing_installation(self):
        shutil.rmtree(self.local / 'skills/alpha')
        self.assertIn('未インストール: alpha', self.audit(1))
        shutil.rmtree(self.local)
        self.assertIn('未インストール=2', self.audit(1))

    def test_audit_unmanaged_is_names_only_and_read_only(self):
        unmanaged = self.local / 'skills/unmanaged'
        unmanaged.mkdir()
        (unmanaged / 'secret.txt').write_text('DO NOT DISPLAY')
        (self.local / 'skills/linked-unmanaged').symlink_to(self.root / 'missing')
        output = self.audit()
        self.assertIn("'unmanaged'", output)
        self.assertIn("'linked-unmanaged'", output)
        self.assertNotIn('secret.txt', output)
        self.assertNotIn('DO NOT DISPLAY', output)

    def test_audit_invalid_catalog(self):
        for content in ('', 'beta\nalpha\n', 'alpha\nalpha\n', '../escape\n'):
            (self.repo / 'managed-skills.txt').write_text(content)
            self.assertIn('エラー:', self.audit(2))

    def test_audit_invalid_source_is_not_missing_installation(self):
        shutil.rmtree(self.local / 'skills/alpha')
        (self.repo / 'skills/alpha/SKILL.md').unlink()
        output = self.audit(2)
        self.assertIn('エラー: alpha:', output)
        self.assertNotIn('未インストール: alpha', output)
        self.assertIn('一致: beta', output)

    def test_audit_invalid_installation_and_error_precedence(self):
        (self.local / 'skills/alpha/SKILL.md').unlink()
        shutil.rmtree(self.local / 'skills/beta')
        output = self.audit(2)
        self.assertIn('エラー: alpha:', output)
        self.assertIn('未インストール: beta', output)
        shutil.rmtree(self.local / 'skills/alpha')
        (self.local / 'skills/alpha').write_text('not a directory')
        self.audit(2)

    def test_audit_roots_and_overlap(self):
        self.audit(2, dict(self.env, CODEX_HOME=str(self.repo)))
        self.audit(2, dict(self.env, CODEX_HOME=str(self.repo / 'skills/alpha')))
        shutil.rmtree(self.local / 'skills')
        (self.local / 'skills').write_text('not a directory')
        self.audit(2)
        self.audit(2, dict(self.env, CODEX_HOME=str(self.local / 'skills/nested')))

    def test_audit_codex_home_and_source_root_symlinks(self):
        alias = self.root / 'alias'
        alias.symlink_to(self.local, target_is_directory=True)
        self.audit(2, dict(self.env, CODEX_HOME=str(alias)))
        source = self.repo / 'skills'
        source.rename(self.repo / 'saved-skills')
        source.symlink_to(self.repo / 'saved-skills', target_is_directory=True)
        self.audit(2)

    def test_audit_symlinks_rejected_without_following(self):
        for base in (self.repo / 'skills/alpha', self.local / 'skills/alpha'):
            for destination in (self.root / 'missing', self.repo / 'skills/beta'):
                link = base / 'link'
                link.symlink_to(destination)
                self.assertIn('エラー: alpha:', self.audit(2))
                link.unlink()
            link = base / '.DS_Store'
            link.symlink_to(self.root / 'missing')
            self.audit(2)
            link.unlink()
        path = self.local / 'skills/alpha'
        shutil.rmtree(path)
        path.symlink_to(self.repo / 'skills/alpha', target_is_directory=True)
        self.audit(2)
        path.unlink()
        path.symlink_to(self.root / 'missing')
        self.audit(2)
        path.unlink()
        shutil.rmtree(self.local / 'skills')
        (self.local / 'skills').symlink_to(self.repo / 'skills', target_is_directory=True)
        self.audit(2)

    def test_audit_empty_directories_and_type_changes(self):
        self.local_file('empty').mkdir()
        (self.repo / 'skills/alpha/type').write_text('file')
        self.local_file('type').mkdir()
        output = self.audit(1)
        self.assertIn("追加: 'empty'", output)
        self.assertIn("変更: 'type'", output)

    def test_audit_unreadable_file_directory_and_catalog(self):
        paths = (self.local_file('SKILL.md'), self.local / 'skills/alpha',
                 self.repo / 'managed-skills.txt')
        for path in paths:
            before = self.snapshot()
            mode = path.stat().st_mode
            path.chmod(0)
            try:
                if os.access(path, os.R_OK):
                    self.skipTest('Current user can read mode-000 files (e.g. root)')
                # Snapshot cannot read these fixtures either; capture the command
                # directly and verify mode/content after restoring access.
                self.run_command('audit-local.sh', expected=2)
                self.assertEqual(path.stat().st_mode & 0o777, 0)
            finally:
                path.chmod(mode)
            self.assertEqual(self.snapshot(), before)

    def test_audit_special_files_rejected(self):
        os.mkfifo(self.local_file('pipe'))
        # snapshot reads regular files only, so invoke directly to avoid the FIFO.
        output = self.run_command('audit-local.sh', expected=2).stdout
        self.assertIn('Unsupported file type', output)

    def test_audit_arguments_rejected(self):
        before = self.snapshot()
        self.run_command('audit-local.sh', 'alpha', expected=2)
        self.assertEqual(self.snapshot(), before)

    def make_claude_home(self, path=None):
        path = path or self.root / 'claude config'
        shutil.copytree(self.local / 'skills', path / 'skills')
        return path

    def test_install_default_target_is_codex(self):
        shutil.rmtree(self.local)
        claude = self.home / '.claude'
        result = self.run_command('install.sh')
        self.assertIn(str(self.local / 'skills'), result.stdout)
        self.assertTrue((self.local / 'skills/alpha/SKILL.md').is_file())
        self.assertFalse(claude.exists())

    def test_install_claude_target_and_home_fallback(self):
        unmanaged = self.local / 'skills/unmanaged'
        unmanaged.mkdir()
        codex_before = self.snapshot(self.local)
        claude = self.root / 'claude config'
        (claude / 'skills/custom').mkdir(parents=True)
        (claude / 'skills/alpha').mkdir()
        (claude / 'skills/alpha/stale.md').write_text('replace me')
        env = dict(self.env, CLAUDE_CONFIG_DIR=str(claude))
        result = self.run_command('install.sh', '--target', 'claude', env=env)
        self.assertIn(str(claude / 'skills'), result.stdout)
        self.assertEqual(sorted(p.name for p in (claude / 'skills').iterdir()),
                         ['alpha', 'beta', 'custom'])
        self.assertFalse((claude / 'skills/alpha/stale.md').exists())
        self.assertEqual(self.snapshot(self.local), codex_before)
        self.run_command('install.sh', '--target', 'claude', env=dict(self.env, CLAUDE_CONFIG_DIR=''))
        self.assertTrue((self.home / '.claude/skills/beta/SKILL.md').is_file())

    def test_install_claude_target_preview_and_selected_skill(self):
        claude = self.make_claude_home()
        (claude / 'skills/alpha/SKILL.md').write_text('# alpha\nclaude only\n')
        (claude / 'skills/beta/extra.md').write_text('keep\n')
        env = dict(self.env, CLAUDE_CONFIG_DIR=str(claude))
        before = self.snapshot()
        # Options and the skill name may come in any order.
        output = self.run_command('install.sh', 'alpha', '--dry-run', '--target', 'claude',
                                  env=env).stdout
        self.assertIn(str(claude / 'skills'), output)
        self.assertIn('-claude only', output)
        self.assertEqual(self.snapshot(), before)
        codex_before = self.snapshot(self.local)
        self.run_command('install.sh', '--target', 'claude', 'alpha', env=env)
        self.assertEqual((claude / 'skills/alpha/SKILL.md').read_bytes(),
                         (self.repo / 'skills/alpha/SKILL.md').read_bytes())
        self.assertEqual((claude / 'skills/beta/extra.md').read_text(), 'keep\n')
        self.assertFalse((claude / 'skills/.codex-skills-install').exists())
        self.assertEqual(self.snapshot(self.local), codex_before)

    def test_install_preview_of_missing_claude_home_writes_nothing(self):
        claude = self.root / 'new claude home'
        before = self.snapshot()
        self.run_command('install.sh', '--target', 'claude', '--dry-run',
                         env=dict(self.env, CLAUDE_CONFIG_DIR=str(claude)))
        self.assertFalse(claude.exists())
        self.assertEqual(self.snapshot(), before)

    def test_install_repeated_or_unknown_options_are_rejected(self):
        before = self.snapshot()
        for args in (('--dry-run', '--dry-run'), ('--target', 'codex', '--target', 'claude'),
                     ('--force',), ('alpha', 'beta'), ('--dry-run', '--target')):
            self.run_command('install.sh', *args, expected=1)
        self.assertEqual(self.snapshot(), before)

    def test_claude_target_diff_import_and_audit(self):
        claude = self.make_claude_home()
        env = dict(self.env, CLAUDE_CONFIG_DIR=str(claude))
        self.run_command('diff-local.sh', '--target', 'claude', 'alpha', env=env)
        self.assertIn('一致=2', self.run_command('audit-local.sh', '--target', 'claude', env=env).stdout)
        (claude / 'skills/alpha/extra.md').write_text('from claude\n')
        before = self.snapshot()
        result = self.run_command('diff-local.sh', '--target', 'claude', 'alpha', expected=1, env=env)
        self.assertIn(str(claude / 'skills/alpha'), result.stdout)
        self.assertIn('extra.md', result.stdout)
        # The default target still compares with the unchanged Codex copy.
        self.run_command('diff-local.sh', 'alpha', env=env)
        output = self.run_command('audit-local.sh', '--target', 'claude', expected=1, env=env).stdout
        self.assertIn(str(claude / 'skills'), output)
        self.assertIn("追加: 'extra.md'", output)
        self.assertEqual(self.snapshot(), before)
        self.run_command('audit-local.sh', env=env)
        self.run_command('import-local.sh', '--target', 'claude', 'alpha', env=env)
        self.assertEqual((self.repo / 'skills/alpha/extra.md').read_text(), 'from claude\n')
        self.assertFalse(self.local_file().exists())

    def test_claude_target_home_fallback(self):
        claude = self.make_claude_home(self.home / '.claude')
        (claude / 'skills/alpha/SKILL.md').write_text('different')
        self.run_command('diff-local.sh', '--target', 'claude', 'alpha', expected=1)
        self.assertIn('差異あり: alpha', self.run_command(
            'audit-local.sh', '--target', 'claude', expected=1).stdout)

    def test_invalid_target_does_not_modify_files(self):
        before = self.snapshot()
        for args in (('--target',), ('--target', 'chatgpt'), ('--target', ''),
                     ('--target', 'Claude'), ('--target=claude',), ('--target', 'claude', 'extra')):
            self.run_command('install.sh', *args, expected=1)
            self.run_command('audit-local.sh', *args, expected=2)
            for script in ('diff-local.sh', 'import-local.sh'):
                self.run_command(script, *args, 'alpha', expected=2)
        self.run_command('diff-local.sh', 'alpha', '--target', 'claude', expected=2)
        self.assertEqual(self.snapshot(), before)

    def test_claude_target_overlap_is_rejected(self):
        before = self.snapshot()
        for home in (self.repo, self.repo / 'skills/alpha', self.repo / 'skills/alpha/missing/nested'):
            env = dict(self.env, CLAUDE_CONFIG_DIR=str(home))
            self.run_command('install.sh', '--target', 'claude', expected=1, env=env)
            self.run_command('audit-local.sh', '--target', 'claude', expected=2, env=env)
            for script in ('diff-local.sh', 'import-local.sh'):
                self.run_command(script, '--target', 'claude', 'alpha', expected=2, env=env)
        self.assertEqual(self.snapshot(), before)

    def test_install_rejects_overlap_and_file_targets(self):
        blocker = self.root / 'blocker'
        blocker.write_text('not a directory')
        before = self.snapshot()
        escape = f'{self.root}/missing/../{self.repo.name}'
        for home in (self.repo, self.repo / 'skills/beta/nested', blocker, blocker / 'child', escape):
            self.run_command('install.sh', expected=1, env=dict(self.env, CODEX_HOME=str(home)))
        self.assertEqual(self.snapshot(), before)

    def assert_all_commands_reject_home(self, variable, home, target=(), **extra):
        env = dict(self.env, **{variable: str(home)}, **extra)
        before = self.snapshot(self.repo)
        self.run_command('install.sh', *target, expected=1, env=env)
        self.run_command('audit-local.sh', *target, expected=2, env=env)
        for script in ('diff-local.sh', 'import-local.sh'):
            for name in ('alpha', 'beta'):
                self.run_command(script, *target, name, expected=2, env=env)
        self.assertEqual(self.snapshot(self.repo), before)

    def test_case_insensitive_alias_of_repository_is_rejected(self):
        alias = self.repo.with_name(self.repo.name.swapcase())
        if not alias.exists():
            self.skipTest('Filesystem is case-sensitive')
        self.assert_all_commands_reject_home('CODEX_HOME', alias)
        self.assert_all_commands_reject_home('CLAUDE_CONFIG_DIR', alias, ('--target', 'claude'))

    def test_parent_of_symlink_is_resolved_physically(self):
        # Logically "a/link/.." is "a", but the kernel resolves it to the
        # parent of "b", so the path really points at the repository.
        (self.root / 'b').mkdir()
        (self.root / 'a').mkdir()
        (self.root / 'a/link').symlink_to(self.root / 'b', target_is_directory=True)
        shutil.copytree(self.repo / 'skills', self.root / 'a' / self.repo.name / 'skills')
        home = f'{self.root}/a/link/../{self.repo.name}'
        self.assert_all_commands_reject_home('CODEX_HOME', home)

    def test_installation_root_nested_in_repository_skill_is_rejected(self):
        nested = self.repo / 'skills/alpha'
        shutil.copytree(self.local / 'skills/beta', nested / 'skills/beta')
        self.assert_all_commands_reject_home('CLAUDE_CONFIG_DIR', nested, ('--target', 'claude'))

    def test_cdpath_does_not_hide_overlap(self):
        # Commands run in self.root, so this relative path is found via CDPATH too.
        relative = f'{self.repo.name}/skills/beta/custom'
        self.assert_all_commands_reject_home(
            'CLAUDE_CONFIG_DIR', relative, ('--target', 'claude'), CDPATH=str(self.root))
        self.assertFalse((self.repo / 'skills/beta/custom').exists())
        # A valid relative installation still works with CDPATH set.
        env = dict(self.env, CLAUDE_CONFIG_DIR='claude config', CDPATH=str(self.root))
        (self.root / 'claude config').mkdir()
        self.run_command('install.sh', '--target', 'claude', env=env)
        self.run_command('diff-local.sh', '--target', 'claude', 'alpha', env=env)
        self.assertTrue((self.root / 'claude config/skills/beta/SKILL.md').is_file())

    def test_missing_parent_before_dot_dot_is_an_error(self):
        home = f'{self.root}/missing/../{self.repo.name}'
        self.assert_all_commands_reject_home('CLAUDE_CONFIG_DIR', home, ('--target', 'claude'))
        result = self.run_command('audit-local.sh', '--target', 'claude', expected=2,
                                  env=dict(self.env, CLAUDE_CONFIG_DIR=home))
        self.assertIn('Missing path must not contain', result.stderr)
        self.assertNotIn('未インストール', result.stdout)

    def test_home_with_newline_in_name_keeps_working(self):
        for variable, target in (('CODEX_HOME', ()), ('CLAUDE_CONFIG_DIR', ('--target', 'claude'))):
            home = self.root / f'new\nline {variable}'
            shutil.copytree(self.repo / 'skills', home / 'skills')
            env = dict(self.env, **{variable: str(home)})
            self.run_command('diff-local.sh', *target, 'alpha', env=env)
            self.run_command('audit-local.sh', *target, env=env)
            (home / 'skills/alpha/extra.md').write_text(f'from {variable}\n')
            self.run_command('import-local.sh', *target, 'alpha', env=env)
            self.assertEqual((self.repo / 'skills/alpha/extra.md').read_text(), f'from {variable}\n')
            shutil.rmtree(home / 'skills')
            self.run_command('install.sh', *target, env=env)
            self.assertTrue((home / 'skills/beta/SKILL.md').is_file())

    def test_broken_symlink_in_home_is_a_configuration_error(self):
        broken = self.root / 'broken'
        broken.symlink_to(self.root / 'nowhere', target_is_directory=True)
        for home in (broken / 'conf', broken):
            self.assert_all_commands_reject_home('CLAUDE_CONFIG_DIR', home, ('--target', 'claude'))
            result = self.run_command('audit-local.sh', '--target', 'claude', expected=2,
                                      env=dict(self.env, CLAUDE_CONFIG_DIR=str(home)))
            self.assertIn('エラー:', result.stderr)
            self.assertNotIn('未インストール', result.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=2)
