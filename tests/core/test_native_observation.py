import sys
import unittest

from dotfiles_core.errors import AdapterError, ProtocolError
from dotfiles_core.native_observation import NativeObservation
from dotfiles_core.protocol import Result


class FakeObservationAdapter:
    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def invoke(self, operation, context):
        self.calls.append((operation, context))
        value = self.answers[operation]
        if isinstance(value, Exception):
            raise value
        return Result(operation, 0, value)


class NativeObservationTests(unittest.TestCase):
    def test_discovery_evidence_and_no_package_queries(self):
        adapter = FakeObservationAdapter({'discovery-path': {'path': '/中文/tool'}})
        item = {'id': 'tool', 'method': 'apt', 'discovery': 'manual:file:home:tool'}
        result = NativeObservation(adapter, '', 'unix').observe(item, 'normal')
        self.assertEqual(result['action'], 'skip')
        self.assertEqual(result['detected_method'], 'manual')
        self.assertEqual(result['detected_paths'], '["/中文/tool"]')
        self.assertEqual([call[0] for call in adapter.calls], ['discovery-path'])
        adapter.answers['discovery-path'] = {'path': ''}
        result = NativeObservation(adapter, '', 'unix').observe(result, 'resume')
        self.assertEqual(result['action'], 'install')
        self.assertEqual(result['reason'], 'resume-recheck-required')
        self.assertEqual(result['detected_paths'], '')
        self.assertEqual(result['decision_reason'], 'no-discovery-match')

    def test_command_fallback_and_environment_gate(self):
        adapter = FakeObservationAdapter({'install-state': {'state': ''}, 'install-command-probe': {'present': True}})
        item = {'id': 'tool', 'method': 'script', 'probe_command': 'tool',
                'environment_status': 'eligible', 'reason': 'provided-by-host:display-only'}
        result = NativeObservation(adapter, 'context', 'unix', '/policy').observe(item, 'resume')
        self.assertEqual(result['action'], 'skip')
        self.assertEqual(result['state'], 'present')
        self.assertEqual(result['reason'], 'resume-already-installed')
        self.assertTrue(all(context['policy_path'] == '/policy' for _, context in adapter.calls))
        adapter.calls.clear()
        for gate in ('provided-by-host', 'environment-not-selected'):
            result.update(reason='custom explanation', environment_status=gate)
            for mode in ('normal', 'resume'):
                self.assertEqual(NativeObservation(adapter, '', 'unix').observe(result, mode), result)
        self.assertEqual(adapter.calls, [])

    def test_windows_inventory_and_unix_docker_target_check(self):
        adapter = FakeObservationAdapter({'install-state': {'state': ''}, 'install-target-check': {}})
        result = NativeObservation(adapter, {}, 'windows').observe({'id': 'tool', 'method': 'winget', 'probe_command': 'missing'}, 'resume')
        self.assertEqual(result['reason'], 'resume-recheck-required')
        self.assertEqual(len(adapter.calls), 1)
        NativeObservation(adapter, '', 'unix').observe({'id': 'docker', 'method': 'docker-ce'}, 'normal')
        self.assertEqual(adapter.calls[-1][0], 'install-target-check')
        adapter.answers['install-state'] = AdapterError('probe failed', 42)
        with self.assertRaises(AdapterError) as error:
            NativeObservation(adapter, '', 'unix').observe({'id': 'tool', 'method': 'apt'}, 'normal')
        self.assertEqual(error.exception.exit_code, 42)
        adapter.answers['install-state'] = {'state': [], 'extra': True}
        with self.assertRaises(ProtocolError):
            NativeObservation(adapter, '', 'unix').observe({'id': 'tool', 'method': 'apt'}, 'normal')

    def test_homebrew_inventory_scoped_to_selection(self):
        adapter = FakeObservationAdapter({'brew-inventory': {'names': ['one', 'two']},
                                          'install-state': {'state': ''}})
        def round_observer():
            return NativeObservation(adapter, 'macos|1|brew', 'unix', inventories={})

        observer = round_observer()
        item = dict(id='tool', method='brew', packages='one two')
        for mode in ('normal', 'resume'):
            self.assertEqual(observer.observe(item, mode)['action'], 'skip')
        self.assertEqual([op for op, _ in adapter.calls], ['brew-inventory'])
        adapter.answers['brew-inventory'] = {'names': []}
        for variant in (dict(packages='one missing'), dict(packages='tap/repo/one'),
                        dict(packages='alias'), dict(method='cask')):
            self.assertEqual(observer.observe({**item, **variant}, 'normal')['action'], 'install')
        self.assertEqual([op for op, _ in adapter.calls].count('install-state'), 4)
        self.assertEqual(round_observer().observe(item, 'resume')['action'], 'install')
        adapter.answers['brew-inventory'] = AdapterError('timeout', 124)
        with self.assertRaises(AdapterError) as failure:
            round_observer().observe(item, 'normal')
        self.assertEqual(failure.exception.exit_code, 124)

    def test_inventory_queries_scale_by_method_and_refresh_each_round(self):
        from dotfiles_core.install_planning import prepare
        from dotfiles_core.native_installation import NativeInstallation

        for size in (2, 32):
            items = prepare([dict(id=f'tool-{i}', packages=f'tool-{i}', method=('brew', 'cask')[i % 2])
                             for i in range(size)], mirrors=False, wsl=False)
            adapter = FakeObservationAdapter({'install-state': {'state': ''}})
            runner = NativeInstallation(adapter, 'macos|1|brew')
            for missing in (set(), {'tool-0', 'tool-1'}):
                adapter.calls.clear()
                adapter.answers['brew-inventory'] = {'names': [row['id'] for row in items
                                                               if row['id'] not in missing]}
                selected = runner.select(items, 'all', 'normal')
                self.assertEqual([row['action'] for row in selected],
                                 ['install' if row['id'] in missing else 'skip' for row in items])
                self.assertEqual([ctx['item']['method'] for op, ctx in adapter.calls
                                  if op == 'brew-inventory'], ['brew', 'cask'])
                self.assertEqual([ctx['item']['id'] for op, ctx in adapter.calls
                                  if op == 'install-state'], sorted(missing))

    @unittest.skipUnless(sys.platform == 'darwin', 'native macOS adapter')
    def test_homebrew_selection_uses_native_inventory_and_refreshes(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from dotfiles_core.install_config import ROOT
        from dotfiles_core.install_planning import request
        from dotfiles_core.native_installation import native_installation

        rows, _ = request('install-prepare', dict(directory=str(ROOT / 'software/items'),
                          platform='macos', mirrors='0', wsl='0'))
        template = next(row for row in rows if row['method'] == 'brew')
        items = [dict(template, id=name, packages=name, discovery='', depends_on='',
                      install_depends_on='', probe_command='') for name in ('one', 'two')]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            brew = root / 'brew'
            log = root / 'calls'
            brew.write_text('#!/bin/sh\ncd "$(dirname "$0")" || exit 1\n'
                            'echo "$*" >> calls\n'
                            'if [ "$#" = 3 ]; then cat inventory; exit $?; fi\n'
                            'exit 1\n')
            brew.chmod(0o700)
            runner = native_installation('unix', '/bin/bash', f'macos|1|{brew}|{root}||||')
            (root / 'inventory').write_text('one 1.0\ntwo 2.0\n')
            self.assertEqual([r['action'] for r in runner.select(items, 'all', 'normal')], ['skip', 'skip'])
            self.assertEqual(log.read_text().splitlines(), ['list --formula --versions'])
            (root / 'inventory').unlink()
            self.assertEqual([r['action'] for r in runner.select(items, 'all', 'resume')], ['install', 'install'])
            self.assertEqual(log.read_text().splitlines()[1:], ['list --formula --versions',
                             'list --formula --versions one', 'list --formula --versions two'])
