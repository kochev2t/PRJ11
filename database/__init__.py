"""Пакет для работы с базой данных SQLite3."""

from .db import (
    DEFAULT_CATEGORY,
    DEFAULT_STATUS,
    DONE_STATUS,
    add_task,
    get_tasks,
    init_db,
    mark_task_done,
)

__all__ = [
    "init_db",
    "add_task",
    "get_tasks",
    "mark_task_done",
    "DEFAULT_STATUS",
    "DONE_STATUS",
    "DEFAULT_CATEGORY",
]
