#!/usr/bin/env bash
# 同步框架到 skills/.../references + 本机 Cursor/Agents skill
# 默认装本机；仅打包：--no-local
# V17.4.116：只同步现行文件；废历史/废脚本不打包并下游删除
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PKG="$ROOT/skills/football-predict-v17"
REF="$PKG/references"

LOCAL=1
for arg in "$@"; do
  case "$arg" in
    --no-local) LOCAL=0 ;;
    --local-cursor) LOCAL=1 ;;
    -h|--help)
      echo "Usage: $0 [--local-cursor|--no-local]"
      exit 0
      ;;
  esac
done

mkdir -p "$REF" "$PKG/scripts"

FILES=(
  p_model手算.txt
  小联赛数据.txt
  五大联赛分析.txt
  世界杯.txt
  完整样例_体彩默认.txt
)

cd "$ROOT"

for f in "${FILES[@]}"; do
  src=""
  if [[ -f "$ROOT/$f" ]]; then
    src="$ROOT/$f"
  elif [[ -f "$ROOT/references/$f" ]]; then
    src="$ROOT/references/$f"
  elif [[ -f "$REF/$f" ]]; then
    src="$REF/$f"
  else
    echo "MISSING source: $f" >&2
    exit 1
  fi
  cp "$src" "$REF/$f"
done

# 只拷现行 md；缺什么就缺，不从旧包回灌
cp "$ROOT"/references/*.md "$REF/" 2>/dev/null || true

# keep package skill body in sync with repo root working copies when present
[[ -f "$ROOT/SKILL.md" ]] && cp "$ROOT/SKILL.md" "$PKG/SKILL.md"
[[ -f "$ROOT/output-template.md" ]] && cp "$ROOT/output-template.md" "$PKG/output-template.md"
[[ -f "$ROOT/防偷懒.md" ]] && cp "$ROOT/防偷懒.md" "$PKG/防偷懒.md"
[[ -f "$ROOT/使用.md" ]] && cp "$ROOT/使用.md" "$PKG/使用.md"
[[ -f "$ROOT/SYNC_STAMP.txt" ]] && cp "$ROOT/SYNC_STAMP.txt" "$PKG/SYNC_STAMP.txt"

SCRIPTS=(structure_gate.py probability_model.py conservative_probability.py lambda_sheet.py pick_2chuan1.py score_ledger_lite.py market_parlay.py)
for s in "${SCRIPTS[@]}"; do
  cp "$ROOT/scripts/$s" "$PKG/scripts/$s"
done

purge_dead() {
  local dest="$1"
  rm -rf "$dest/references/rules" "$dest/rules"
  rm -f \
    "$dest/references/版本史.md" \
    "$dest/references/专闸详表.md" \
    "$dest/references/投注分析专家_人设提示词.txt" \
    "$dest/references/01a-认真拆模板.md" \
    "$dest/references/票面校验.md" \
    "$dest/references/外部模型启动卡.txt" \
    "$dest/references/球赛预测框架.txt" \
    "$dest/references/trap_confirmation_template.md" \
    "$dest/scripts/lint_draft.py" \
    "$dest/scripts/lint_execution.py" \
    "$dest/scripts/check_day.py" \
    "$dest/scripts/deep_away_trap.py" \
    "$dest/scripts/gen_rma_detail_table.py" \
    "$dest/scripts/audit_delivery.py" \
    "$dest/scripts/test_audit_delivery.py" \
    "$dest/scripts/test_execution_gate.py" \
    "$dest/scripts/test_lint_conservative.py" \
    "$dest/scripts/check_skill_pack.py" \
    "$dest/scripts/score_ledger.py" \
    "$dest/scripts/backtest_structure_gate.py" \
    "$dest/scripts/clause_heatmap.py" \
    "$dest/scripts/score_geometry.py" \
    "$dest/scripts/intelligence_checklist.py" \
    "$dest/scripts/red_flag_scanner.py"
}

# 仓内包先清幽灵
purge_dead "$PKG"

sync_local_skill() {
  local dest="$1"
  mkdir -p "$dest" "$dest/scripts" "$dest/references"
  cp "$PKG/SKILL.md" "$PKG/output-template.md" "$dest/"
  [[ -f "$PKG/防偷懒.md" ]] && cp "$PKG/防偷懒.md" "$dest/"
  [[ -f "$PKG/使用.md" ]] && cp "$PKG/使用.md" "$dest/"
  [[ -f "$PKG/SYNC_STAMP.txt" ]] && cp "$PKG/SYNC_STAMP.txt" "$dest/"
  # 先清空 references 再拷，避免旧幽灵残留
  rm -rf "$dest/references"
  mkdir -p "$dest/references"
  cp -R "$REF/." "$dest/references/"
  mkdir -p "$dest/scripts"
  for s in "${SCRIPTS[@]}"; do
    cp "$PKG/scripts/$s" "$dest/scripts/$s"
  done
  purge_dead "$dest"
}

if [[ "$LOCAL" -eq 1 ]]; then
  CUR="$ROOT/.cursor/skills/football-predict-v17"
  sync_local_skill "$CUR"
  sync_local_skill "$HOME/.cursor/skills/football-predict-v17"
  AGENTS="$HOME/.agents/skills/football-predict-v17"
  mkdir -p "$AGENTS"
  sync_local_skill "$AGENTS"
  echo "OK also synced → ${AGENTS}"
  STORE_BASE="$HOME/Library/Application Support/Cursor/AgentStores/cursor_agent_stores"
  shopt -s nullglob
  for skills_dir in "$STORE_BASE"/*/files/skills; do
    if [[ -d "$skills_dir/football-predict-v17" ]]; then
      sync_local_skill "$skills_dir/football-predict-v17"
      echo "OK also synced → ${skills_dir}/football-predict-v17"
    fi
  done
  GROK_STORE_BASE="$HOME/.grok/agent-host-daemon/cursor_agent_stores"
  for skills_dir in "$GROK_STORE_BASE"/*/files/skills; do
    if [[ -d "$skills_dir/football-predict-v17" ]]; then
      sync_local_skill "$skills_dir/football-predict-v17"
      echo "OK also synced → ${skills_dir}/football-predict-v17"
    fi
  done
  echo "OK synced → ${REF} + 本机 Cursor (${CUR} 与 ~/.cursor/skills/football-predict-v17)"
else
  purge_dead "$PKG"
  echo "OK synced → ${REF}（--no-local 未装本机）"
fi
