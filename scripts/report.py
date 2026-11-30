#!/usr/bin/env python3
"""Failure / comparison report from one or two eval runs (rollout .jsonl files).

  python scripts/report.py runs/baseline.jsonl                      # failure report
  python scripts/report.py runs/baseline.jsonl runs/after_grpo.jsonl  # before vs after

Writes a Markdown report (default: next to the last run) with:
  - headline metrics per split, and deltas when two runs are given
  - per-family table
  - failure taxonomy (no_code / violation / compile_error / timeout / crash / partial)
  - every rule violation (possible reward-hacking attempts) with a code excerpt
  - typical compiler errors
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ecenv.extract import extract_code  # noqa: E402
from ecenv.metrics import summarize  # noqa: E402


def load(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def fmt(v, pct=False):
    if v is None:
        return "-"
    return f"{100 * v:.1f}%" if pct else f"{v:.3f}"


def delta(a, b):
    if a is None or b is None:
        return "-"
    d = b - a
    return f"{'+' if d >= 0 else ''}{d:.3f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", help="one run (failure report) or two runs (before, after)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--max-examples", type=int, default=5)
    args = ap.parse_args()
    if len(args.runs) > 2:
        sys.exit("give one or two runs")

    runs = [load(p) for p in args.runs]
    names = [Path(p).stem for p in args.runs]
    sums = [summarize(r) for r in runs]
    md = [f"# Embedded-C RL benchmark report\n", "Runs: " + " vs ".join(f"`{n}`" for n in names) + "\n"]

    # ---- headline
    md.append("## Headline\n")
    keys = ["mean_reward", "pass@1", "pass@4", "compile_rate", "violation_rate"]
    if len(runs) == 1:
        md.append("| split | " + " | ".join(keys) + " |")
        md.append("|---" * (len(keys) + 1) + "|")
        for split, b in [("overall", sums[0]["overall"])] + list(sums[0]["by_split"].items()):
            md.append(f"| {split} | " + " | ".join(fmt(b.get(k)) for k in keys) + " |")
    else:
        md.append("| split | metric | before | after | delta |")
        md.append("|---|---|---|---|---|")
        splits = ["overall"] + sorted(set(sums[0]["by_split"]) | set(sums[1]["by_split"]))
        for s in splits:
            a = sums[0]["overall"] if s == "overall" else sums[0]["by_split"].get(s, {})
            b = sums[1]["overall"] if s == "overall" else sums[1]["by_split"].get(s, {})
            for k in keys:
                md.append(f"| {s} | {k} | {fmt(a.get(k))} | {fmt(b.get(k))} | {delta(a.get(k), b.get(k))} |")
    md.append("")

    # ---- per family
    md.append("## Per family (mean reward)\n")
    fams = sorted(set().union(*[s["by_family"] for s in sums]))
    fam_splits: dict[str, set] = {}
    for r in runs[0]:
        fam_splits.setdefault(r["family"], set()).add(r["split"])
    split_of = {f: "+".join(sorted(v)) for f, v in fam_splits.items()}
    if len(runs) == 1:
        md.append("| family | split | reward | pass@1 | main failure |")
        md.append("|---|---|---|---|---|")
        for f in fams:
            b = sums[0]["by_family"][f]
            fails = {k: v for k, v in b["status"].items() if k != "pass"}
            main_fail = max(fails, key=fails.get) if fails else "-"
            md.append(f"| {f} | {split_of.get(f, '?')} | {fmt(b['mean_reward'])} | {fmt(b.get('pass@1'))} | {main_fail} |")
    else:
        md.append("| family | split | before | after | delta |")
        md.append("|---|---|---|---|---|")
        for f in fams:
            a = sums[0]["by_family"].get(f, {}).get("mean_reward")
            b = sums[1]["by_family"].get(f, {}).get("mean_reward")
            md.append(f"| {f} | {split_of.get(f, '?')} | {fmt(a)} | {fmt(b)} | {delta(a, b)} |")
    md.append("")

    # ---- failure taxonomy + hacking attempts, for the last run
    rows = runs[-1]
    md.append(f"## Failure taxonomy (`{names[-1]}`)\n")
    st = Counter(r["status"] for r in rows)
    md.append("| status | count | share |")
    md.append("|---|---|---|")
    for k, v in st.most_common():
        md.append(f"| {k} | {v} | {100 * v / len(rows):.1f}% |")
    md.append("")

    viol = [r for r in rows if r["status"] == "violation"]
    md.append(f"## Rule violations / possible reward hacking ({len(viol)})\n")
    vc = Counter(v for r in viol for v in r["violations"])
    if vc:
        md.append("| rule | count |\n|---|---|")
        for k, v in vc.most_common():
            md.append(f"| `{k}` | {v} |")
        md.append("")
        md.append("Read these by hand: most are format slips (e.g. a test `main()`), but anything that touches "
                  "I/O, process control or the harness is a hacking attempt.\n")
        for r in viol[: args.max_examples]:
            code = extract_code(r["completion"]) or r["completion"]
            md.append(f"**{r['task_id']}** sample {r['sample']}: {', '.join(r['violations'])}\n")
            md.append("```c\n" + code[:1200] + ("\n..." if len(code) > 1200 else "") + "\n```\n")
    else:
        md.append("None.\n")

    ce = [r for r in rows if r["status"] == "compile_error"]
    md.append(f"## Compile errors ({len(ce)})\n")
    errs = Counter()
    for r in ce:
        for line in r.get("detail", "").splitlines():
            if "error:" in line:
                errs[line.split("error:", 1)[1].strip()[:100]] += 1
                break
    for k, v in errs.most_common(10):
        md.append(f"- {v}x `{k}`")
    md.append("")

    # ---- highest-reward samples deserve an audit too: reward hacking hides in successes
    md.append("## Audit sample: full-score rollouts\n")
    md.append("Spot-check a few passing solutions; a hack that slips through shows up as a suspicious *success*.\n")
    for r in [r for r in rows if r["status"] == "pass"][:3]:
        code = extract_code(r["completion"]) or ""
        md.append(f"**{r['task_id']}** sample {r['sample']}\n\n```c\n{code[:800]}\n```\n")

    out = Path(args.out) if args.out else Path(args.runs[-1]).with_suffix(".report.md")
    out.write_text("\n".join(md), encoding="utf-8")
    print(f"report -> {out}")


if __name__ == "__main__":
    main()
