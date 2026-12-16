# FootballPredictions · 足球预测框架

体彩/竞彩足球分析 Agent Skill。按 `SKILL.md` 的三步执行：挑选最多 5 场，逐场分析，分开给出推荐单和博单。

完整用法 → [使用.md](./使用.md) · 作业细则与交卷模版 → [SKILL.md](./SKILL.md)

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

外部模型分贴时只贴 `SKILL.md`。

## 维护

修改框架文件后同步仓内 skill 包：

```bash
bash scripts/sync-skill-bundle.sh --no-local
```

需要同时更新本机 Cursor/Agents 时去掉 `--no-local`。`README.md` 只留仓库根，其余执行文件由同步脚本复制进 `skills/football-predict-v17/`。

历史变更以 git 为准；skill 包内不保留废脚本与旧版本史。

## 免责声明

仅供研究与学习；不构成投注建议；足球结果存在不确定性。
