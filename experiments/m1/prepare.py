"""Assemble an isolated copy of the measured M1 family. No solver execution."""
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = 'be1ceda6388eb3b1d0894c7768fe947a9a1e0ea8'
RESULTS = ROOT / 'results/m1'


def materialize(target):
    """Reconstruct every variant and check its exact benchmark source digest."""
    manifest = json.loads((RESULTS / 'manifest.json').read_bytes())
    src = (HERE / 'M1.py').read_bytes()
    for variant in ['M1'] + sorted(f.stem for f in (HERE / 'variants').glob('*.patch')):
        file = 'base.py' if variant == 'C' else variant + '.py'
        hashes = {x['hashes'][file] for group, x in manifest.items()
                  if group != 'bfast' and file in x['hashes']}
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp) / 'parity_i1.py'
            entry.write_bytes(src)
            if variant != 'M1':
                patch = HERE / 'variants' / (variant + '.patch')
                subprocess.run(['git','apply','--no-index','--whitespace=nowarn',str(patch)],
                               check=True, cwd=tmp)
            code = entry.read_bytes()
        if hashlib.sha256(code).hexdigest() not in hashes:
            raise ValueError(f'Wrong version of {variant}')
        compile(code, file, 'exec')
        (target / (variant + '.py')).write_bytes(code)
        print(variant, 'OK')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path, help='New directory outside the checkout')
    parser.add_argument('--sources-only', action='store_true')
    args = parser.parse_args()
    dest = args.destination.resolve()
    if dest.is_relative_to(ROOT):
        parser.error('Use a new directory outside the repo')
    dest.mkdir(parents=True, exist_ok=False)
    materialize(dest)
    if args.sources_only:
        return
    package = dest / 'pkg'
    package.mkdir()
    subprocess.run(['git','archive','--format=zip','-o',str(dest/'base.zip'),
                    BASE,'solver','checker'], cwd=ROOT, check=True)
    shutil.unpack_archive(dest / 'base.zip', package)
    native = package / 'solver/parity_i1'
    shutil.copyfile(dest/'M1.py', native/'parity_i1.py')
    for folder in ['support','variants','native']:
        for file in (HERE / folder).glob('*.py'):
            if not file.name.startswith('check_'):
                shutil.copyfile(file, native/file.name)
    for path in [native/'bin/sparrow_i1', package/'solver/PS_WARM/bin/rebuilt_irregular',
                 package/'solver/PS_WARM/bin/warm_runner']:
        path.chmod(0o755)
    if hashlib.sha256((native/'bin/sparrow_i1').read_bytes()).hexdigest() != json.loads(
            (HERE/'rust/engines.json').read_bytes())['M1']:
        raise ValueError('Incorrect native engine')
    subprocess.run(['rustc','--edition=2021','-O','--crate-type','cdylib',
                    'kernel.rs','-o',str(native/'libfast.so')],cwd=HERE/'native',check=True)
    shutil.copyfile(HERE/'paired.py', dest/'paired.py')
    shutil.copyfile(RESULTS/'groups.json', dest/'groups.json')
    print('Prepared', dest)


if __name__ == '__main__':
    main()
