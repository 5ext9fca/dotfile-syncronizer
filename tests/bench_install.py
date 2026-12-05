"""Benchmark the public macOS installer using isolated synthetic declarations."""
import argparse
from collections import Counter
import json
from importlib.metadata import version
import os
from pathlib import Path
import platform
import shutil
from statistics import median
import subprocess
import sys
import tempfile
import time

from dotfile_viewer.software import write_catalog

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests/fixtures/benchmark'
PACKAGES = {f'bench-{i:02d}': 'brew' if i % 2 == 0 else 'cask' for i in range(12)}


def fixture(base):
    catalog = base / 'catalog'
    write_catalog({name: dict(schema_version=1, install={'macos': dict(
        order='20', method=method, packages=name, source_kind='default')})
        for name, method in PACKAGES.items()}, catalog / 'software/items')
    profiles = catalog / 'workflow/profiles'
    profiles.mkdir(parents=True)
    (profiles / 'bench.conf').write_text('schema_version=3\nsoftware=all\n')
    binary = base / 'bin'
    binary.mkdir()
    shutil.copyfile(FIXTURE / 'brew', binary / 'brew')
    (binary / 'brew').chmod(0o755)


def run(checkout, base, missing, count=False):
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        home = Path(tmp)
        env = {k: v for k, v in os.environ.items() if not k.startswith(('DOTFILES_', 'XDG_', 'PYTHON', 'BENCH_'))
               and k not in ('BASH_ENV', 'ENV')}
        env.update(HOME=tmp, PATH=str(base / 'bin') + os.pathsep + os.defpath,
                   DOTFILES_PYTHON=sys.executable, BENCH_PREFIX=str(base),
                   PYTHONDONTWRITEBYTECODE='1')
        counts = home / 'counts'
        if count:
            env.update(BENCH_COUNTS=str(counts), PYTHONPATH=os.pathsep.join(map(str, (FIXTURE, checkout))))
        start = time.perf_counter()
        result = subprocess.run([checkout / 'install/macos.sh', '--dry-run', '--profile', 'bench',
                                 '--catalog', base / 'catalog'], env=env, cwd=checkout,
                                capture_output=True, text=True)
        elapsed = time.perf_counter() - start
        unexpected = base / 'unexpected'
        if unexpected.exists():
            raise RuntimeError(f'Unexpected Brew command: {unexpected.read_text().strip()}')
        if result.returncode:
            raise RuntimeError(f'Installer exited {result.returncode}:\n{result.stderr}\n{result.stdout}')
        summary = result.stdout.split('Installation item summary:\n')[-1].split('Stage packages:')[0]
        rows = [line.split('|') for line in summary.splitlines()]
        actual = [(row[0], row[1], row[3]) for row in rows]
        expected = [(name, 'planned', 'requested') if name in missing else
                    (name, 'skipped', 'already-installed') for name in PACKAGES]
        if sorted(actual) != sorted(expected):
            raise RuntimeError(f'Unexpected decisions: {actual}')
        if count:
            calls = Counter(counts.read_text().splitlines())
            if not calls['publish-report']:
                raise RuntimeError('Report counter did not observe any publications')
            return {key: calls[key] for key in ('formula.inventory', 'cask.inventory',
                    'formula.package', 'cask.package', 'publish-report',
                    'runtime-check', 'native-input', 'native-result')}
        return elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--baseline-checkout', type=Path)
    args = parser.parse_args()
    if sys.platform != 'darwin' or sys.version_info[:2] != (3, 14) or args.runs < 1:
        parser.error('requires macOS, Python 3.14 and a positive --runs')
    roots = {'current': ROOT}
    if args.baseline_checkout:
        roots['baseline'] = args.baseline_checkout.resolve()
    print(json.dumps(dict(platform=platform.platform(), architecture=platform.machine(),
                          python=platform.python_version(), viewer=version('dotfile-viewer'),
                          commits={k: subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=v,
                                  text=True).strip() for k, v in roots.items()})), flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        fixture(base)
        for scenario, missing in [('installed', set()), ('partial', {'bench-00', 'bench-01'})]:
            for method, kind in [('brew', 'formula'), ('cask', 'cask')]:
                names = [n for n, m in PACKAGES.items() if m == method and n not in missing]
                (base / kind).write_text('\n'.join(names) + '\n')
            samples = {key: [] for key in roots}
            for i in range(args.runs + 1):
                for key in (list(roots) if i % 2 else reversed(roots)):
                    phase = f'run {i}/{args.runs}' if i else 'warm-up'
                    print(f'{scenario} {key}: {phase}', file=sys.stderr, flush=True)
                    elapsed = run(roots[key], base, missing)
                    if i:
                        samples[key].append(round(elapsed, 3))
            for key, values in samples.items():
                print(json.dumps(dict(scenario=scenario, checkout=key, seconds=values,
                      median=median(values), minimum=min(values), maximum=max(values),
                      calls=run(roots[key], base, missing, count=True))), flush=True)


if __name__ == '__main__':
    main()
