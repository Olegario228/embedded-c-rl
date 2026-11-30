"""Prompt construction. Keep this stable: changing the prompt changes the benchmark."""
from __future__ import annotations

from .tasks import TaskInstance

# Bump PROMPT_VERSION whenever SYSTEM_PROMPT or user_message changes: scores from different
# versions are not comparable. It is recorded in every eval summary and training run config.
#   v1: original prompt.
#   v2: the static rule was ambiguous; models (61% of Qwen2.5-Coder-3B baseline answers) made the
#       required API functions static as well, which cannot link. v2 says explicitly which are which.
PROMPT_VERSION = 2

SYSTEM_PROMPT = (
    "You are an expert embedded C engineer. Implement exactly what is asked in portable C11.\n"
    "Rules:\n"
    "- The header task.h shown in the task is already included before your code. "
    "Do not redefine its types or macros.\n"
    "- Do not write main(). Do not do any I/O, dynamic allocation or process control.\n"
    "- You may include only <stdint.h>, <stdbool.h>, <stddef.h>, <string.h>, <limits.h>, <math.h>.\n"
    "- The functions declared in task.h must NOT be static: define them exactly as declared there. "
    "Any additional helper functions or global variables you add must be declared static.\n"
    "- Answer with a single ```c code block containing the implementation."
)


def user_message(task: TaskInstance) -> str:
    return (
        f"{task.prompt}\n\n"
        f"task.h:\n```c\n{task.header}```\n\n"
        f"Write the implementation of: {', '.join(task.functions)}."
    )


def build_messages(task: TaskInstance) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message(task)},
    ]
