from pathlib import Path
import unittest
from unittest.mock import patch

from dotfiles_core.apply_entry import request, session_path
from dotfiles_core.contracts import Contract
from dotfiles_core.errors import AdapterError
from dotfiles_core.protocol import Result
from test_apply_execution import row


class Native:
    def __init__(self):
        self.calls = []
        self.fs = self
        self.adapter = self
        self.operations = {'apply-query': ('shell',)}

    def value(self, query, path):
        self.calls.append((query, path))
        return path

    def entry(self, path):
        return type('Entry', (), {'kind': 'absent'})()

    def invoke(self, operation, context):
        self.calls.append((operation, context))
        return Result(operation, 0, {})


class ApplyEntryTests(unittest.TestCase):
    def context(self, **changes):
        return dict(style='unix', native_shell='/bin/bash', dry='0', plan_only='0',
                    config='/config', backup='/backup', owner_pid='123', repo='/repo',
                    manager='apt', cargo_home='/cargo', npm_config='/npmrc', mirror_config='/mirrors') | changes

    def test_candidates_survive_execution_and_are_cleaned_on_failure(self):
        scratch = []
        native = Native()

        def plan(operation, context):
            directory = Path(context['scratch'])
            self.assertTrue(directory.is_dir())
            scratch.append(directory)
            return [row('/target')], []

        def execute(*args):
            self.assertTrue(scratch[0].is_dir())
            raise AdapterError('failed', 23)

        with patch('dotfiles_core.apply_entry.NativeExecution', return_value=native), \
             patch('dotfiles_core.apply_entry.mirror_request', side_effect=plan), \
             patch('dotfiles_core.apply_entry.execute', side_effect=execute):
            with self.assertRaises(AdapterError):
                request('mirror-entry-native', self.context())
        self.assertFalse(scratch[0].exists())

    def test_plan_returns_contract_without_execution(self):
        with patch('dotfiles_core.apply_entry.NativeExecution', return_value=Native()), \
             patch('dotfiles_core.apply_entry.mirror_request', return_value=([row('/target')], [])), \
             patch('dotfiles_core.apply_entry.execute') as execute:
            value, lines = request('mirror-entry-native', self.context(plan_only='1'))
        self.assertEqual(value, '\n'.join(lines))
        self.assertEqual(Contract.load('apply-plan').read(value)[0]['target'], '/target')
        execute.assert_not_called()

    def test_retired_workflow_configuration_is_rejected(self):
        from dotfiles_core.errors import ProtocolError
        with self.assertRaises(ProtocolError):
            request('apply-workflow-native', self.context())

    def test_restore_uses_whole_native_boundary_without_planning(self):
        native = Native()
        with patch('dotfiles_core.apply_entry.NativeExecution', return_value=native):
            request('apply-restore-native', self.context(journal='/journal', dry='1'))
        self.assertIn(('apply-restore', {'journal': '/journal', 'dry': True}), native.calls)

    def test_session_collision_uses_suffix_without_creating_directory(self):
        observed = []
        def exists(path):
            observed.append(path)
            return len(observed) == 1
        candidate = session_path('/backup', 'unix', '123', exists)
        self.assertTrue(candidate.endswith('-123.1'))
        self.assertEqual(candidate, observed[1])
