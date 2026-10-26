#!/usr/bin/env python3
"""Run commands only in disposable repositories and fake local installations."""
import os
from pathlib import Path
import shutil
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

    def run_command(self, script, *args, expected=0, env=None):
        result = subprocess.run(
            [str(self.repo / 'scripts' / script), *args], cwd=self.root,
            env=self.env if env is None else env, capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def snapshot(self, base=None):
        return {str(p.relative_to(base or self.root)):
                (p.read_bytes(), p.stat().st_mode, p.stat().st_mtime_ns)
                for p in (base or self.root).rglob('*') if p.is_file()}

    def local_file(self, name='extra.md'):
        return self.local / 'skills/alpha' / name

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


if __name__ == '__main__':
    unittest.main(verbosity=2)
