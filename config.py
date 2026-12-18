"""Настройки бота. Токен читается из файла .env (см. .env.example)."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Папка, в которой лежит этот файл, то есть корень проекта
BASE_DIR = Path(__file__).resolve().parent

# load_dotenv() читает файл .env и добавляет его значения в переменные окружения
load_dotenv(BASE_DIR / ".env")

# Токен бота, который выдаёт @BotFather в Telegram
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
