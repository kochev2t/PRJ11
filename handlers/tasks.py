"""Обработчики команд для работы с задачами: /add, /list, /list_csv, /done."""

import html

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, Message

from database import (
    DEFAULT_CATEGORY,
    DEFAULT_STATUS,
    add_task,
    get_tasks,
    mark_task_done,
)
from keyboards import ADD_BUTTON, CSV_BUTTON, LIST_BUTTON
from services import format_datetime, format_tasks, get_author, tasks_to_csv

router = Router(name="tasks")


class AddTaskForm(StatesGroup):
    """Состояния диалога добавления задачи.

    State (состояние) — это "режим", в котором находится конкретный пользователь.
    Пока пользователь в состоянии waiting_for_text, его следующие сообщения
    попадают в обработчик process_task_text внизу этого файла.
    """

    waiting_for_text = State()


def _parse_task_input(raw: str) -> tuple[str, str]:
    """Разбирает ввод пользователя на категорию и текст задачи.

    Формат: "Категория | Текст задачи".
    Пример: "Работа | Подготовить отчёт" -> ("Работа", "Подготовить отчёт").
    Если символа "|" нет, категория будет "Общее", а весь текст — задачей.
    """
    if "|" in raw:
        category, text = raw.split("|", 1)
        category = category.strip() or DEFAULT_CATEGORY
        return category, text.strip()
    return DEFAULT_CATEGORY, raw.strip()


async def _save_task(message: Message, text: str, category: str) -> None:
    """Сохраняет задачу в базу данных и отправляет подтверждение."""
    author = get_author(message)
    task_id, created_at = add_task(text=text, user=author, category=category)

    # Каждое поле — на отдельной строке, как и в списке задач /list.
    # html.escape нужен, потому что сообщения отправляются в HTML-режиме.
    await message.answer(
        "✅ Задача добавлена\n"
        f"🔷 ID: {task_id}\n"
        f"📝 {html.escape(text)}\n"
        f"🗂 Категория: {html.escape(category)}\n"
        f"📌 Статус: {html.escape(DEFAULT_STATUS)}\n"
        f"👤 {html.escape(author)}\n"
        f"🕒 {format_datetime(created_at)}"
    )


# Реагируем и на команду /add, и на нажатие кнопки «➕ Добавить задачу»
@router.message(Command("add"))
@router.message(F.text == ADD_BUTTON)
async def cmd_add(message: Message, state: FSMContext) -> None:
    """/add или кнопка «Добавить задачу» — добавить задачу.

    Два способа:
    1) /add Купить хлеб или /add Работа | Купить хлеб — задача сохраняется сразу;
    2) просто /add (или нажатие кнопки) — бот попросит прислать текст задачи
       следующим сообщением.

    Категорию можно указать перед текстом через "|": "Работа | Купить хлеб".
    Если категорию не указывать, задача попадёт в категорию «Общее».
    """
    text = (message.text or "").strip()

    if text == ADD_BUTTON:
        # Пришло нажатие кнопки — текста задачи в нём нет, будем ждать его отдельно
        raw = ""
    else:
        # Отделяем текст задачи от команды: "/add Купить хлеб" -> ["/add", "Купить хлеб"]
        parts = text.split(maxsplit=1)
        raw = parts[1].strip() if len(parts) > 1 else ""

    # Разбираем "Категория | Текст задачи"
    category, task_text = _parse_task_input(raw)

    if task_text:
        # Текст уже есть — сохраняем сразу
        await state.clear()
        await _save_task(message, task_text, category)
        return

    # Текста нет — запоминаем, что ждём его следующим сообщением
    await state.set_state(AddTaskForm.waiting_for_text)
    await message.answer(
        "✍️ Напишите текст задачи одним сообщением.\n"
        "🗂 Можно указать категорию: <code>Работа | Купить хлеб</code>\n"
        "❌ Чтобы отменить добавление, отправьте /cancel."
    )


# Реагируем и на команду /list, и на нажатие кнопки «📋 Показать все задачи»
@router.message(Command("list"))
@router.message(F.text == LIST_BUTTON)
async def cmd_list(message: Message, state: FSMContext) -> None:
    """/list или кнопка «Показать все задачи» — показать все задачи."""
    # Пользователь переключился на другую команду — отменяем незавершённое добавление
    await state.clear()

    tasks = get_tasks()
    if not tasks:
        await message.answer(
            "📭 Список задач пока пуст.\n"
            f"Добавьте первую задачу кнопкой «{ADD_BUTTON}» или командой /add"
        )
        return

    # format_tasks возвращает список сообщений (одно может не поместиться в лимит Telegram)
    for chunk in format_tasks(tasks):
        await message.answer(chunk)


# Реагируем и на команду /list_csv, и на нажатие кнопки «📎 Скачать задачи в CSV»
@router.message(Command("list_csv"))
@router.message(F.text == CSV_BUTTON)
async def cmd_list_csv(message: Message, state: FSMContext) -> None:
    """/list_csv или кнопка «Скачать задачи в CSV» — отправить CSV-файл со всеми задачами."""
    await state.clear()

    tasks = get_tasks()
    csv_bytes = tasks_to_csv(tasks)

    # BufferedInputFile — файл, содержимое которого уже лежит в памяти (байты)
    document = BufferedInputFile(csv_bytes, filename="tasks.csv")
    await message.answer_document(
        document,
        caption=f"📎 Все задачи в формате CSV (всего: {len(tasks)})",
    )


@router.message(Command("done"))
async def cmd_done(message: Message, state: FSMContext) -> None:
    """/done <id> — отметить задачу выполненной (например: /done 1)."""
    await state.clear()

    # Отделяем номер задачи от команды: "/done 1" -> ["/done", "1"]
    parts = (message.text or "").split(maxsplit=1)
    number = parts[1].strip() if len(parts) > 1 else ""

    if not number.isdigit():
        await message.answer(
            "⚠️ Укажите номер задачи, например: <code>/done 1</code>\n"
            "Посмотреть номера можно командой /list"
        )
        return

    task_id = int(number)
    if mark_task_done(task_id):
        await message.answer(f"✅ Задача <b>#{task_id}</b> отмечена выполненной")
    else:
        await message.answer(
            f"⚠️ Задача <b>#{task_id}</b> не найдена. Посмотрите номера в /list"
        )


# Этот обработчик стоит последним: он ловит любые сообщения пользователя,
# который сейчас находится в состоянии ожидания текста задачи.
# Команды и кнопки сюда не попадают — их раньше перехватывают обработчики выше.
@router.message(AddTaskForm.waiting_for_text)
async def process_task_text(message: Message, state: FSMContext) -> None:
    """Получает текст задачи, когда бот ждёт его после команды /add или нажатия кнопки."""
    text = (message.text or "").strip()

    # Если пришла команда (например, /cancel) — отменяем добавление
    if text.startswith("/"):
        await state.clear()
        await message.answer("❌ Добавление задачи отменено. Выберите действие на клавиатуре.")
        return

    # Пустой текст или сообщение без текста (фото, стикер) не подходят
    if not text:
        await message.answer("⚠️ Текст задачи не может быть пустым. Напишите задачу текстом:")
        return

    # Разбираем "Категория | Текст задачи" (если категории нет — будет «Общее»)
    category, task_text = _parse_task_input(text)
    if not task_text:
        await message.answer(
            "⚠️ Текст задачи не может быть пустым. Напишите задачу после символа «|»:"
        )
        return

    # Всё в порядке: выходим из состояния ожидания и сохраняем задачу
    await state.clear()
    await _save_task(message, task_text, category)
