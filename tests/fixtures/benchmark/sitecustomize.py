"""Count report publication only in the separate, untimed benchmark pass."""
import os
import sys

if 'core-request' in sys.argv and os.environ.get('BENCH_COUNTS'):
    from dotfiles_core.protocol import Adapter

    invoke = Adapter.invoke

    def counted(self, operation, context):
        if operation == 'publish-report':
            with open(os.environ['BENCH_COUNTS'], 'a') as log:
                print(operation, file=log)
        return invoke(self, operation, context)

    Adapter.invoke = counted
