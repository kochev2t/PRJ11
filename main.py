"""Точка входа: запуск Telegram-бота для командной работы над задачами.

Запуск:  python main.py
Перед запуском создайте файл .env с токеном бота (см. .env.example).
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from config import BOT_TOKEN
from database import init_db
from handlers import start, tasks
from keyboards import ADD_BUTTON, CSV_BUTTON, LIST_BUTTON, START_BUTTON


async def main() -> None:
    # Логи показывают в консоли, что происходит с ботом (запуск, ошибки и т.д.)
    logging.basicConfig(level=logging.INFO)

    # Без токена бот не сможет подключиться к Telegram — подсказываем, что делать
    if not BOT_TOKEN:
        print(
            "Ошибка: не найден токен бота.\n"
            "Создайте в папке проекта файл .env (пример — в .env.example) и добавьте строку:\n"
            "BOT_TOKEN=ваш_токен_от_BotFather"
        )
        return

    # Bot — объект, через который мы общаемся с Telegram API.
    # parse_mode=HTML разрешает использовать теги <b>, <i> и т.п. в тексте ответов.
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

    # Dispatcher получает сообщения от Telegram и передаёт их нужным обработчикам
    dp = Dispatcher()

    # Подключаем роутеры (обработчики команд).
    # Порядок важен: сообщение сначала проверяется обработчиками start, затем tasks.
    dp.include_router(start.router)
    dp.include_router(tasks.router)

    # Создаём таблицу tasks в базе данных, если её ещё нет
    init_db()

    # Меню команд: пользователь увидит его в Telegram рядом с полем ввода.
    # Описания берём из тех же констант, что и подписи кнопок, — они всегда совпадают.
    await bot.set_my_commands(
        [
            BotCommand(command="start", description=START_BUTTON),
            BotCommand(command="add", description=ADD_BUTTON),
            BotCommand(command="list", description=LIST_BUTTON),
            BotCommand(command="done", description="✅ Отметить задачу выполненной"),
            BotCommand(command="list_csv", description=CSV_BUTTON),
        ]
    )

    print("Бот запущен. Нажмите Ctrl+C, чтобы остановить.")
    # start_polling бесконечно запрашивает у Telegram новые сообщения
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен.")
