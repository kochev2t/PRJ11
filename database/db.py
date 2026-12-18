"""Работа с базой данных SQLite3.

База — это обычный файл tasks.db в корне проекта.
В нём одна таблица tasks:
    id         — номер задачи (заполняется автоматически);
    text       — текст задачи;
    user       — кто добавил задачу (@username или имя);
    created_at — дата и время создания в формате "ГГГГ-ММ-ДД ЧЧ:ММ:СС";
    status     — статус задачи: "Новая" или "Выполнена";
    category   — категория задачи (по умолчанию "Общее").
"""

import sqlite3
from datetime import datetime
from pathlib import Path

# Путь к файлу базы данных: папка database/ -> поднимаемся на уровень выше (корень проекта)
DB_PATH = Path(__file__).resolve().parent.parent / "tasks.db"

# Значения по умолчанию для новых задач
DEFAULT_STATUS = "Новая"
DONE_STATUS = "Выполнена"
DEFAULT_CATEGORY = "Общее"


def _get_connection() -> sqlite3.Connection:
    """Открывает новое подключение к базе данных."""
    connection = sqlite3.connect(DB_PATH)
    # row_factory = sqlite3.Row позволяет обращаться к колонкам по имени: row["text"]
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    """Создаёт таблицу tasks, если её ещё нет. Вызывается один раз при запуске бота."""
    connection = _get_connection()
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                user TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Новая',
                category TEXT NOT NULL DEFAULT 'Общее'
            )
            """
        )

        # Миграция для старых баз: если таблица была создана до появления колонок
        # status и category, добавляем их командой ALTER TABLE.
        # PRAGMA table_info(tasks) возвращает список колонок таблицы.
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(tasks)")}
        if "status" not in columns:
            connection.execute(
                "ALTER TABLE tasks ADD COLUMN status TEXT NOT NULL DEFAULT 'Новая'"
            )
        if "category" not in columns:
            connection.execute(
                "ALTER TABLE tasks ADD COLUMN category TEXT NOT NULL DEFAULT 'Общее'"
            )

        connection.commit()  # сохраняем изменения на диск
    finally:
        connection.close()  # подключение всегда нужно закрывать


def add_task(
    text: str, user: str, category: str = DEFAULT_CATEGORY
) -> tuple[int, str]:
    """Добавляет задачу в таблицу tasks и возвращает её id и дату создания.

    Новая задача всегда получает статус «Новая».
    Категория по умолчанию — «Общее».
    """
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    category = category.strip() or DEFAULT_CATEGORY

    connection = _get_connection()
    try:
        # Знаки ? — это подстановка параметров. Так безопаснее, чем склеивать строку SQL.
        cursor = connection.execute(
            "INSERT INTO tasks (text, user, created_at, status, category) "
            "VALUES (?, ?, ?, ?, ?)",
            (text, user, created_at, DEFAULT_STATUS, category),
        )
        connection.commit()
        return cursor.lastrowid, created_at
    finally:
        connection.close()


def get_tasks() -> list[sqlite3.Row]:
    """Возвращает все задачи в порядке добавления (сначала самые старые)."""
    connection = _get_connection()
    try:
        cursor = connection.execute(
            "SELECT id, text, user, created_at, status, category "
            "FROM tasks ORDER BY id"
        )
        return cursor.fetchall()
    finally:
        connection.close()


def mark_task_done(task_id: int) -> bool:
    """Меняет статус задачи на «Выполнена».

    Возвращает True, если задача с таким id нашлась, иначе False.
    """
    connection = _get_connection()
    try:
        cursor = connection.execute(
            "UPDATE tasks SET status = ? WHERE id = ?",
            (DONE_STATUS, task_id),
        )
        connection.commit()
        # rowcount — сколько строк изменилось (0, если задачи с таким id нет)
        return cursor.rowcount > 0
    finally:
        connection.close()
