"""Benchmark metrics over graded rollouts."""
from __future__ import annotations

from collections import Counter, defaultdict
from math import comb


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased pass@k estimator (Chen et al., 2021): 1 - C(n-c, k) / C(n, k)."""
    if k > n:
        raise ValueError("k must be <= n")
    if n - c < k:
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)


def summarize(rows: list[dict], ks: tuple[int, ...] = (1, 4)) -> dict:
    """rows: dicts with task_id, family, split, reward, status. Several rows per task = samples."""
    by_task: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_task[r["task_id"]].append(r)

    def block(task_ids: list[str]) -> dict:
        rs = [r for t in task_ids for r in by_task[t]]
        if not rs:
            return {}
        out = {
            "tasks": len(task_ids),
            "samples": len(rs),
            "mean_reward": sum(r["reward"] for r in rs) / len(rs),
            "compile_rate": sum(r["status"] in ("partial", "pass", "timeout", "crash", "no_result") for r in rs) / len(rs),
            "violation_rate": sum(r["status"] == "violation" for r in rs) / len(rs),
            "status": dict(Counter(r["status"] for r in rs)),
        }
        n_min = min(len(by_task[t]) for t in task_ids)
        for k in ks:
            if k <= n_min:
                vals = [pass_at_k(len(by_task[t]), sum(r["status"] == "pass" for r in by_task[t]), k) for t in task_ids]
                out[f"pass@{k}"] = sum(vals) / len(vals)
        return out

    tasks_by_split: dict[str, list[str]] = defaultdict(list)
    tasks_by_family: dict[str, list[str]] = defaultdict(list)
    for t, rs in by_task.items():
        tasks_by_split[rs[0]["split"]].append(t)
        tasks_by_family[rs[0]["family"]].append(t)

    return {
        "overall": block(list(by_task)),
        "by_split": {s: block(ts) for s, ts in sorted(tasks_by_split.items())},
        "by_family": {f: block(ts) for f, ts in sorted(tasks_by_family.items())},
    }


def format_summary(summary: dict) -> str:
    lines = []

    def row(name: str, b: dict) -> str:
        p1 = b.get("pass@1", float("nan"))
        p4 = b.get("pass@4", float("nan"))
        return (f"{name:<16} tasks={b['tasks']:>3}  n={b['samples']:>4}  reward={b['mean_reward']:.3f}  "
                f"pass@1={p1:.3f}  pass@4={p4:.3f}  compile={b['compile_rate']:.2f}  viol={b['violation_rate']:.2f}")

    lines.append(row("OVERALL", summary["overall"]))
    for s, b in summary["by_split"].items():
        lines.append(row(f"split:{s}", b))
    lines.append("")
    for f, b in summary["by_family"].items():
        lines.append(row(f, b))
    return "\n".join(lines)
