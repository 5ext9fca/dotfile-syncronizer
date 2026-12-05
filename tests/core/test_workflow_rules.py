"""Shared profile/stage fixtures retain independent expected wire output."""
import tempfile
from pathlib import Path
from unittest.mock import patch
import unittest

from dotfiles_core.install_config import ROOT, rows
from dotfiles_core.workflow_rules import WorkflowRuleError, settings, profile_text, read_profile, stage_plan


class WorkflowRuleTests(unittest.TestCase):
    def test_profiles(self):
        root = ROOT / 'tests/fixtures/workflow'
        expected = (root / 'expected.txt').read_text().splitlines()
        for name, outcome in rows(root / 'cases.tsv'):
            with self.subTest(name=name):
                if outcome == 'invalid':
                    with self.assertRaises(WorkflowRuleError):
                        read_profile(root / f'{name}.conf')
                else:
                    self.assertEqual(profile_text(read_profile(root / f'{name}.conf')), expected)

    def test_external_catalog_requires_viewer_profile(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict('os.environ', DOTFILES_CATALOG=directory):
            path = Path(directory) / 'workflow/profiles/custom.conf'
            path.parent.mkdir(parents=True)
            entry = ROOT / 'workflow/profiles/custom.conf'
            path.write_text('schema_version=2\ninstall=all\ncomponents=none\nshell=none\nmirrors=none\nwsl=none\nwsl_profile=none\n')
            with self.assertRaises(WorkflowRuleError):
                read_profile(entry)
            path.write_text('schema_version=3\nsoftware=all\n')
            self.assertEqual(read_profile(entry)['install'], 'all')

    def test_stages(self):
        root = ROOT / 'tests/fixtures/workflow/stages'
        for name, platform, profile, only, start, mirrors, registry, outcome in rows(root / 'cases.tsv'):
            with self.subTest(name=name):
                path = root / 'legacy.tsv' if registry == '-' else root / registry
                arguments = (platform, settings((root / f'{profile}.conf').read_text()), '' if only == '-' else only,
                             '' if start == '-' else start, mirrors == '1', path)
                if outcome == 'invalid':
                    with self.assertRaises(WorkflowRuleError):
                        stage_plan(*arguments)
                else:
                    self.assertEqual([stage.text() for stage in stage_plan(*arguments)],
                                     (root / f'{name}.expected').read_text().splitlines())

    def test_format_follows_registry_order(self):
        profile = {'shell': 'none', 'install': 'all', 'ignored': 'value'}
        self.assertEqual(profile_text(profile), ['install=all', 'shell=none'])
