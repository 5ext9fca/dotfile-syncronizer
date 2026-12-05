"""Count launcher operations and report publication only in the separate, untimed benchmark pass."""
import os
import sys

if (os.environ.get('BENCH_COUNTS') and os.path.basename(sys.argv[0]) == 'launch.py'
        and sys.argv[1:2] in (['runtime-check'], ['native-input'], ['native-result'])):
    with open(os.environ['BENCH_COUNTS'], 'a') as log:
        print(sys.argv[1], file=log)

if 'core-request' in sys.argv and os.environ.get('BENCH_COUNTS'):
    from dotfiles_core.protocol import Adapter

    invoke = Adapter.invoke

    def counted(self, operation, context):
        if operation == 'publish-report':
            with open(os.environ['BENCH_COUNTS'], 'a') as log:
                print(operation, file=log)
        return invoke(self, operation, context)

    Adapter.invoke = counted
