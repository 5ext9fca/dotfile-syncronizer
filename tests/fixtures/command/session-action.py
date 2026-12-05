"""Run a synthetic stage through the real session and publication boundary."""
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from dotfiles_core.errors import AdapterError
from dotfiles_core.native_workflow import NativeSession, request
from dotfiles_core.workflow_session import StageExecution

directory, shell, child = sys.argv[1:]


def execute(self, action, report, metadata, log):
    with log.open('w') as stream:
        code = subprocess.call([shell, child, action, report, metadata], stdout=stream,
                               stderr=subprocess.STDOUT)
    return StageExecution(code)


with patch.object(NativeSession, 'execute', execute):
    try:
        request('workflow-session-native', dict(style='unix', native_shell=shell, directory=directory))
    except AdapterError as exc:
        sys.exit(exc.exit_code)
