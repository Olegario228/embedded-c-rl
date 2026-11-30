"""Task loading.

A task *family* lives in tasks/<family>/ and contains:
  task.json  - metadata, prompt/header templates and a list of parameter variants
  test.c     - hidden tests (never shown to the model); uses harness.h
  ref.c      - reference solution, used only to validate the environment

Templates use $NAME / ${NAME} placeholders (string.Template), so C braces need no escaping.
For every integer parameter X, the helpers ${X_hex2}, ${X_hex4} and ${X_hex8} are also
available (e.g. 0x07, 0x1021).

Parameters whose name starts with "_" are prompt-only. All other parameters are also passed
to the compiler as -DP_NAME=value, so test.c / ref.c can use them (the P_ prefix keeps
them from colliding with identifiers in the model's code).

Splits:
  train     - every variant except the last one of each family
  test      - the last variant of each family (held-out parameters, seen family)
  test_ood  - every variant of a family marked "holdout_family": true (unseen family)
A family with a single variant (and no holdout flag) is train-only.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from string import Template

REPO_ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = REPO_ROOT / "tasks"
HARNESS_DIR = REPO_ROOT / "harness"

SPLITS = ("train", "test", "test_ood")


@dataclass(frozen=True)
class TaskInstance:
    family: str
    variant: int
    split: str
    difficulty: int
    prompt: str
    header: str
    defines: dict = field(hash=False)
    test_source: str = field(repr=False, hash=False)
    ref_source: str = field(repr=False, hash=False)
    functions: tuple = ()

    @property
    def id(self) -> str:
        return f"{self.family}/v{self.variant}"


def _template_vars(params: dict) -> dict:
    out = {}
    for k, v in params.items():
        key = k.lstrip("_")
        out[key] = v
        if isinstance(v, int) and not isinstance(v, bool):
            out[f"{key}_hex2"] = f"0x{v & 0xFF:02X}"
            out[f"{key}_hex4"] = f"0x{v & 0xFFFF:04X}"
            out[f"{key}_hex8"] = f"0x{v & 0xFFFFFFFF:08X}"
    return out


def _defines(params: dict) -> dict:
    d = {}
    for k, v in params.items():
        if k.startswith("_"):
            continue
        if isinstance(v, bool):
            v = int(v)
        d[f"P_{k}"] = str(v)
    return d


def load_family(family_dir: Path) -> list[TaskInstance]:
    meta = json.loads((family_dir / "task.json").read_text(encoding="utf-8"))
    test_src = (family_dir / "test.c").read_text(encoding="utf-8")
    ref_src = (family_dir / "ref.c").read_text(encoding="utf-8")
    variants = meta.get("variants") or [{}]
    holdout = bool(meta.get("holdout_family", False))
    out = []
    for i, params in enumerate(variants):
        if holdout:
            split = "test_ood"
        elif len(variants) > 1 and i == len(variants) - 1:
            split = "test"
        else:
            split = "train"
        tv = _template_vars(params)
        out.append(
            TaskInstance(
                family=meta["family"],
                variant=i,
                split=split,
                difficulty=int(meta.get("difficulty", 1)),
                prompt=Template(meta["prompt"]).substitute(tv).strip(),
                header=Template(meta["header"]).substitute(tv).strip() + "\n",
                defines=_defines(params),
                test_source=test_src,
                ref_source=ref_src,
                functions=tuple(meta["functions"]),
            )
        )
    return out


def load_tasks(split: str | list[str] | None = None, families: list[str] | None = None,
               tasks_dir: Path = TASKS_DIR) -> list[TaskInstance]:
    """Load task instances. `split` may be None (all), one split name or a list of names."""
    if isinstance(split, str):
        split = [split]
    tasks: list[TaskInstance] = []
    for d in sorted(p for p in tasks_dir.iterdir() if (p / "task.json").exists()):
        for t in load_family(d):
            if split and t.split not in split:
                continue
            if families and t.family not in families:
                continue
            tasks.append(t)
    return tasks


def get_task(task_id: str, tasks_dir: Path = TASKS_DIR) -> TaskInstance:
    family, v = task_id.split("/v")
    for t in load_family(tasks_dir / family):
        if t.variant == int(v):
            return t
    raise KeyError(task_id)
