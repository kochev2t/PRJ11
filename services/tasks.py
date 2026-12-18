"""Вспомогательные функции для списка задач: автор, текст для /list, CSV-файл."""

import csv
import html
import io
import sqlite3
from datetime import datetime

from aiogram.types import Message

# Максимальная длина одного сообщения в Telegram — 4096 символов.
# Берём с запасом, чтобы сообщение точно поместилось.
MAX_MESSAGE_LENGTH = 4000

# В списке задач длинный текст показываем не целиком, а первые 300 символов
MAX_TEXT_PREVIEW = 300


def get_author(message: Message) -> str:
    """Возвращает имя автора задачи: @username или полное имя, если username нет."""
    user = message.from_user
    if user is None:
        return "Неизвестный"
    if user.username:
        return f"@{user.username}"
    return user.full_name


def _shorten(text: str, limit: int = MAX_TEXT_PREVIEW) -> str:
    """Обрезает слишком длинный текст и добавляет многоточие."""
    if len(text) <= limit:
        return text
    return text[:limit] + "..."


def format_datetime(created_at: str) -> str:
    """Преобразует дату из базы "2026-12-18 12:25:39" в удобный вид "18.12.2026 12:25"."""
    try:
        moment = datetime.strptime(created_at, "%Y-%m-%d %H:%M:%S")
        return moment.strftime("%d.%m.%Y %H:%M")
    except ValueError:
        # Если дата в базе оказалась в другом формате — показываем как есть, без ошибки
        return created_at


def format_tasks(tasks: list[sqlite3.Row]) -> list[str]:
    """Формирует красивые сообщения со списком задач для команды /list.

    Каждый пункт выводится с новой строки:

        📋 Список задач (всего: 1)
        🔷 ID: 1
        📝 Тест
        🗂 Категория: Общее
        📌 Статус: Новая
        👤 @kochev2t
        🕒 18.12.2026 12:25

    Возвращает список строк: если задач много, текст не поместится в одно
    сообщение Telegram, поэтому он делится на несколько частей.
    """
    # HTML-теги работают, потому что бот отправляет сообщения в режиме parse_mode=HTML.
    # Текст задач экранируем через html.escape, чтобы символы < и > не ломали разметку.
    header = f"📋 Список задач (всего: {len(tasks)})\n"
    chunks: list[str] = []
    current = header

    for number, task in enumerate(tasks, start=1):
        # Каждое поле задачи — на отдельной строке
        block = (
            f"🔷 ID: {task['id']}\n"
            f"📝 {html.escape(_shorten(task['text']))}\n"
            f"🗂 Категория: {html.escape(task['category'])}\n"
            f"📌 Статус: {html.escape(task['status'])}\n"
            f"👤 {html.escape(task['user'])}\n"
            f"🕒 {format_datetime(task['created_at'])}"
        )
        # Пустая строка между задачами (после последней она не нужна)
        if number < len(tasks):
            block += "\n\n"

        # Если блок не помещается в текущее сообщение — начинаем новое
        if len(current) + len(block) > MAX_MESSAGE_LENGTH:
            chunks.append(current)
            current = ""
        current += block

    if current:
        chunks.append(current)
    return chunks


def tasks_to_csv(tasks: list[sqlite3.Row]) -> bytes:
    """Собирает задачи в CSV-файл и возвращает его содержимое в виде байтов."""
    # StringIO — это "текстовый файл в памяти": на диск ничего не записываем
    buffer = io.StringIO()

    # Разделитель — точка с запятой ";", а не запятая.
    # Excel в русской локали считает запятую десятичным разделителем и не делит
    # строку "1,Тест,@user,..." на колонки. С ";" он сразу раскладывает данные
    # по столбцам. Если в тексте задачи встретится ";", csv сам возьмёт его в кавычки.
    # lineterminator="\r\n" — стандартный перенос строки Windows, чтобы каждая
    # задача была отдельной строкой таблицы.
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")

    # Первая строка CSV — названия колонок.
    # Кроме исходных четырёх колонок добавили «status» (Статус) и «category» (Категория).
    writer.writerow(["id", "text", "user", "created_at", "status", "category"])
    for task in tasks:
        writer.writerow(
            [
                task["id"],
                task["text"],
                task["user"],
                task["created_at"],
                task["status"],
                task["category"],
            ]
        )

    # Кодируем в utf-8-sig: BOM в начале файла помогает Excel правильно открыть кириллицу
    return buffer.getvalue().encode("utf-8-sig")
