"""Обработчик команды /start."""

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from keyboards import START_BUTTON, main_keyboard

# Роутер — это "коробка" с обработчиками. В main.py он подключается к диспетчеру.
router = Router(name="start")


# Обработчик срабатывает и на команду /start, и на нажатие кнопки с подписью START_BUTTON.
# Два декоратора подряд — это два условия для одной и той же функции.
@router.message(CommandStart())
@router.message(F.text == START_BUTTON)
async def cmd_start(message: Message, state: FSMContext) -> None:
    """Отвечает на /start и на кнопку «Приветствие и помощь»: здоровается и показывает клавиатуру."""
    # Сбрасываем возможное незавершённое добавление задачи
    await state.clear()

    await message.answer(
        "👋 Привет! Я бот для командной работы над задачами.\n\n"
        "Что я умею:\n"
        "➕ /add — добавить задачу (например: /add Купить хлеб)\n"
        "🗂 Категорию можно указать так: <code>/add Работа | Купить хлеб</code>\n"
        "📋 /list — показать все задачи\n"
        "✅ /done — отметить задачу выполненной (например: /done 1)\n"
        "📎 /list_csv — скачать все задачи файлом CSV\n\n"
        "💡 Удобнее всего нажимать кнопки внизу экрана — они делают то же самое.",
        reply_markup=main_keyboard(),
    )
