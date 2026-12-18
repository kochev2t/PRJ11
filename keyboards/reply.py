"""Клавиатуры бота и подписи к кнопкам.

Текст на кнопке — это одновременно описание команды в меню Telegram.
Кнопка обычной (Reply) клавиатуры просто отправляет свой текст как сообщение,
поэтому обработчики в handlers/ сравнивают текст сообщения с этими константами.
Меняете подпись здесь — она меняется и на кнопке, и в меню команд.
"""

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

# Подписи кнопок (они же — описания команд в меню Telegram)
START_BUTTON = "👋 Приветствие и помощь"
ADD_BUTTON = "➕ Добавить задачу"
LIST_BUTTON = "📋 Показать все задачи"
CSV_BUTTON = "📎 Скачать задачи в CSV"


def main_keyboard() -> ReplyKeyboardMarkup:
    """Основная клавиатура с кнопками, подписанными понятными описаниями.

    Нажатие кнопки отправляет её текст как обычное сообщение, а обработчики
    в handlers/ ловят этот текст и выполняют нужную команду.
    """
    keyboard = [
        [KeyboardButton(text=ADD_BUTTON), KeyboardButton(text=LIST_BUTTON)],
        [KeyboardButton(text=CSV_BUTTON), KeyboardButton(text=START_BUTTON)],
    ]
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,  # компактный размер кнопок
        input_field_placeholder="Выберите действие...",
    )
