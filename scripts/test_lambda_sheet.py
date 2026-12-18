"""lambda_sheet 的算术校验。"""
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'lambda_sheet.py'
BASE = [
    '--league-home', '1.5', '--league-away', '1.1',
    '--gf-h', '1.8', '--ga-h', '1.2', '--n-h', '10',
    '--gf-a', '1.0', '--ga-a', '1.4', '--n-a', '8', '--k', '4',
]


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def test_shrinkage_and_lambdas():
    result = run(*BASE)
    assert result.returncode == 0, result.stderr
    assert '调整后率：H进=1.714' in result.stdout
    assert 'n_H=10｜n_A=8｜k=4' in result.stdout
    assert 'λ_H=1.6381' in result.stdout
    assert 'λ_A=1.1004' in result.stdout


def test_k_defaults_to_6_and_inputs_are_validated():
    default = run(*BASE[:-2])
    assert default.returncode == 0, default.stderr
    assert 'k=6' in default.stdout
    assert run(*BASE, '--k', '0').returncode != 0
    assert run(*BASE, '--n-h', '-1').returncode != 0


if __name__ == '__main__':
    test_shrinkage_and_lambdas()
    test_k_defaults_to_6_and_inputs_are_validated()
    print('lambda_sheet tests OK')
