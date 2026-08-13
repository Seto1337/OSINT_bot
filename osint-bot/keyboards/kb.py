import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔍 Найти по нику GitHub")],
            [KeyboardButton(text="👤 Найти по ФИО")],
            [KeyboardButton(text="📧 Найти по Email")],
            [KeyboardButton(text="📊 Сравнить двух пользователей")],
            [KeyboardButton(text="ℹ️ О боте")],
        ],
        resize_keyboard=True
    )


def profile_actions(username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📁 Репозитории", callback_data=f"repos:{username}"),
            InlineKeyboardButton(text="📈 Активность", callback_data=f"activity:{username}"),
        ],
        [
            InlineKeyboardButton(text="🤖 AI-анализ кода", callback_data=f"ai_analyze:{username}"),
        ],
        [
            InlineKeyboardButton(text="🌐 Открыть профиль", url=f"https://github.com/{username}"),
        ]
    ])


def back_to_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_menu")]
    ])
