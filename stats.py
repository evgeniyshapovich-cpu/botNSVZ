import json
import os
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot, types

USERS_FILE = "users.json"


# --- Работа с файлом пользователей ---
def load_users():
    """Загружаем пользователей из файла."""
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            try:
                return json.load(f)  # { "123456": "2025-08-11" }
            except json.JSONDecodeError:
                return {}
    return {}


def save_users(users_dict):
    """Сохраняем пользователей в файл."""
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users_dict, f, ensure_ascii=False, indent=2)


# --- Глобальное хранилище ---
users_dict = load_users()


# --- Регистрация нового пользователя ---
def register_user(user_id: int):
    """Добавляем пользователя, если его ещё нет."""
    user_id_str = str(user_id)
    today_str = datetime.now().strftime("%Y-%m-%d")
    if user_id_str not in users_dict:
        users_dict[user_id_str] = today_str
        save_users(users_dict)


# --- Получение текста статистики ---
def get_stats_text() -> str:
    today_str = datetime.now().strftime("%Y-%m-%d")
    total_users = len(users_dict)
    new_today = sum(1 for date in users_dict.values() if date == today_str)

    return (
        "📊 <b>Статистика бота</b>\n\n"
        f"👥 Всего пользователей: <b>{total_users}</b>\n"
        f"🆕 Новых за сегодня: <b>{new_today}</b>"
    )


# --- Отправка статистики ---
async def send_daily_stats(bot: Bot, admin_chat: int):
    await bot.send_message(admin_chat, get_stats_text(), parse_mode="HTML")


# --- Запуск планировщика ---
def setup_scheduler(bot: Bot, admin_chat: int):
    """Настраиваем ежедневную отправку статистики в 11:00."""
    scheduler = AsyncIOScheduler(timezone="Europe/Minsk")
    scheduler.add_job(send_daily_stats, "cron", hour=11, minute=0, args=[bot, admin_chat])
    scheduler.start()
