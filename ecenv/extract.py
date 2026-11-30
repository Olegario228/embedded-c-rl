"""Pull the C code out of a model completion."""
from __future__ import annotations

import re

_FENCE = re.compile(r"```[ \t]*([A-Za-z0-9_+-]*)[^\n]*\n(.*?)```", re.DOTALL)
_C_LANGS = {"", "c", "h", "c99", "c11"}
_TASK_INCLUDE = re.compile(r'^\s*#\s*include\s*[<"]task\.h[>"]\s*$', re.MULTILINE)


def strip_reasoning(text: str) -> str:
    """Drop <think>...</think> reasoning (Qwen3-style) so code inside it is ignored."""
    if "</think>" in text:
        return text.rsplit("</think>", 1)[1]
    return text


def extract_code(completion: str) -> str | None:
    """Return the last fenced C code block, or None if there is none.

    We deliberately do NOT accept unfenced code: the output format is part of the task,
    and a clear format makes the reward less ambiguous.
    """
    text = strip_reasoning(completion)
    blocks = [(lang.lower(), body) for lang, body in _FENCE.findall(text)]
    c_blocks = [body for lang, body in blocks if lang in _C_LANGS]
    if not c_blocks:
        return None
    code = c_blocks[-1]
    # The grader adds #include "task.h" itself; a duplicate is harmless but noisy.
    code = _TASK_INCLUDE.sub("", code)
    return code.strip() + "\n" if code.strip() else None
