# FootballPredictions · 足球预测框架

体彩/竞彩足球预测框架 + 可分发 Agent Skill。**当前执行版 = 分析优先版**，细则以 `SKILL.md` 为准。

- 默认研究 5 场，主要精力用于核心情报、攻防对位、比赛剧本与反证。
- 同一动态尾部截断比分矩阵派生胜平负、让球、总进球与精确比分。
- 实际 SP 使用 `p_be=1/SP`、`EV=p_model×SP-1`；保守概率由 λ 区间角点脚本导出。
- 研究二串一（V17.4.109+）：合计 SP≥2 + 联合 p_model 最高即可出，保守 EV 只记账不作闸；取格与交票格式见 SKILL V17.4.110。单关/三串仍须整票保守 EV>0。研究 5 场不等于必须买 5 场，可以空仓。
- 日夹只交 `01-竞彩分析.md` + `pred-ledger.csv`。
- 复盘与校准为独立任务，不占用当场分析时间；短期 ROI 不代表概率准确。

完整用法 → [使用.md](./使用.md) · 作业细则 → [SKILL.md](./SKILL.md) · 输出格式 → [output-template.md](./output-template.md)

仓库：https://github.com/yuansql/FootballPredictions

## 安装

```bash
# Skills CLI
npx skills add yuansql/FootballPredictions --skill football-predict-v17

# 或 Git 克隆
git clone https://github.com/yuansql/FootballPredictions.git
cd FootballPredictions
bash scripts/sync-skill-bundle.sh

# 或 OpenSkills
openskills install yuansql/FootballPredictions
```

外部模型分贴时只贴 `SKILL.md` 与 `output-template.md`；需要概率公式时再贴 `references/p_model手算.txt`。

## 维护

修改框架文件后同步仓内 skill 包：

```bash
bash scripts/sync-skill-bundle.sh --no-local
```

需要同时更新本机 Cursor/Agents 时去掉 `--no-local`。`README.md` 只留仓库根，其余执行文件由同步脚本复制进 `skills/football-predict-v17/`。

历史变更以 git 为准；skill 包内不保留废脚本与旧版本史。

## 免责声明

仅供研究与学习；不构成投注建议；足球结果存在不确定性。
