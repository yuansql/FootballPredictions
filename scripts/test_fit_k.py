"""fit_k 的时间前推与选参校验。"""
import csv
import tempfile
from pathlib import Path

from fit_k import fit_league, load_matches, walk_loss


def write_season(path, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"])
        writer.writeheader()
        writer.writerows(rows)


def synthetic_matches():
    teams = [f"T{i}" for i in range(8)]
    rows = []
    day = 1
    # 强弱分明：编号小的队主场进球更多。重复两轮主客，保证可评估场次。
    for round_no in range(8):
        for i, home in enumerate(teams):
            away = teams[(i + 1 + round_no) % len(teams)]
            if home == away:
                continue
            rows.append({
                "Div": "T",
                "Date": f"{day:02d}/08/2024",
                "HomeTeam": home,
                "AwayTeam": away,
                "FTHG": 3 if i < 3 else 1,
                "FTAG": 0 if i < 3 else 1,
            })
            day += 1
            if day > 28:
                day = 1
    return rows


def test_future_match_does_not_change_past_loss():
    rows = synthetic_matches()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "season.csv"
        write_season(path, rows)
        matches = load_matches([path])
        base, n_base = walk_loss(matches, 4, warmup=10)
        mutated = list(matches)
        mutated[-1] = dict(mutated[-1], hg=9, ag=9)
        changed, n_changed = walk_loss(mutated, 4, warmup=10)
        assert n_base == n_changed
        # 只改最后一场比分，前面各场的预测损失不变，均值只被最后一场拉动。
        assert changed != base
        earlier, _ = walk_loss(matches[:-1], 4, warmup=10)
        earlier_mut, _ = walk_loss(mutated[:-1], 4, warmup=10)
        assert earlier == earlier_mut


def test_fit_requires_enough_matches():
    rows = synthetic_matches()[:20]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "short.csv"
        write_season(path, rows)
        result = fit_league(load_matches([path]))
        assert result["usable"] is False


if __name__ == "__main__":
    test_future_match_does_not_change_past_loss()
    test_fit_requires_enough_matches()
    print("fit_k tests OK")
