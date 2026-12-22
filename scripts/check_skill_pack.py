#!/usr/bin/env python3
"""现行 skill 包自检：源仓与 skills/football-predict-v17 一致；无废文件。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "skills" / "football-predict-v17"

CURRENT_SCRIPTS = [
    "probability_model.py",
    "conservative_probability.py",
    "lambda_sheet.py",
    "pick_2chuan1.py",
    "score_ledger_lite.py",
    "fit_k.py",
]
DEAD = [
    "output-template.md",
    "references/版本史.md",
    "references/专闸详表.md",
    "references/投注分析专家_人设提示词.txt",
    "scripts/lint_draft.py",
    "scripts/audit_delivery.py",
    "scripts/score_ledger.py",
    "scripts/structure_gate.py",
    "scripts/test_draw_tie.py",
]
CORE = ["SKILL.md", "使用.md", "防偷懒.md"]


def main() -> int:
    errors: list[str] = []
    for name in CORE:
        source, packaged = ROOT / name, PKG / name
        if not packaged.is_file() or source.read_bytes() != packaged.read_bytes():
            errors.append(f"pack mismatch: {name}")
    for source in (ROOT / "references").rglob("*"):
        if not source.is_file() or source.suffix == ".pyc":
            continue
        packaged = PKG / "references" / source.relative_to(ROOT / "references")
        if not packaged.is_file() or source.read_bytes() != packaged.read_bytes():
            errors.append(f"pack mismatch: references/{source.relative_to(ROOT / 'references')}")
    for name in CURRENT_SCRIPTS:
        source, packaged = ROOT / "scripts" / name, PKG / "scripts" / name
        if not packaged.is_file() or source.read_bytes() != packaged.read_bytes():
            errors.append(f"pack mismatch: scripts/{name}")
    for rel in DEAD:
        if (ROOT / rel).exists():
            errors.append(f"dead still in root: {rel}")
        if (PKG / rel).exists():
            errors.append(f"dead still in pack: {rel}")
    for ref in ("references/取证速查.md", "references/p_model手算.txt", "references/lambda工作表.md", "references/k-validated.json"):
        if not (ROOT / ref).is_file():
            errors.append(f"missing: {ref}")
    print("\n".join(errors) or "OK")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
