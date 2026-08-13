import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest

from keyboards.kb import main_menu, profile_actions, back_to_menu
from services.github_service import get_user, get_repos, get_user_events, analyze_repos, analyze_activity
from services.formatters import format_profile, format_repos, format_activity, format_compare, format_name_search, format_email_search
from services.search_service import search_by_name, search_by_email
from services.ai_service import analyze_code_quality

router = Router()


class SearchStates(StatesGroup):
    waiting_username = State()
    waiting_compare_1 = State()
    waiting_compare_2 = State()
    waiting_name = State()
    waiting_email = State()


# /start
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "👋 Привет! Я *GitHub Аналитик*.\n\n"
        "Что умею:\n"
        "• 🔍 Найти профиль по нику GitHub\n"
        "• 👤 Поиск по ФИО в открытых источниках\n"
        "• 📧 Найти GitHub аккаунт по email\n"
        "• 📊 Сравнить двух разработчиков\n\n"
        "Выбери действие 👇",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )


# О боте
@router.message(F.text == "ℹ️ О боте")
async def about(message: Message):
    await message.answer(
        "🤖 *GitHub Аналитик*\n\n"
        "Использует официальное публичное API GitHub.\n"
        "Работает только с публично доступными данными.\n\n"
        "🔗 [GitHub API Docs](https://docs.github.com/en/rest)\n\n"
        "Лимит запросов:\n"
        "• Без токена: 60 запросов/час\n"
        "• С токеном: 5000 запросов/час",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )


# Поиск по нику
@router.message(F.text == "🔍 Найти по нику GitHub")
async def search_start(message: Message, state: FSMContext):
    await state.set_state(SearchStates.waiting_username)
    await message.answer("🔍 Введи никнейм пользователя на GitHub:")


@router.message(SearchStates.waiting_username)
async def search_user(message: Message, state: FSMContext):
    username = message.text.strip().lstrip("@")
    if not username:
        await message.answer("❌ Введи корректный никнейм.")
        return

    await state.clear()
    msg = await message.answer("⏳ Загружаю данные...")

    user = await get_user(username)
    if not user:
        await msg.edit_text(f"❌ Пользователь `{username}` не найден.", parse_mode="Markdown")
        return

    repos = await get_repos(username)
    stats = analyze_repos(repos)
    text = format_profile(user, stats)

    await msg.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=profile_actions(username),
        disable_web_page_preview=True
    )


# Поиск по ФИО (не работает)
@router.message(F.text == "👤 Найти по ФИО")
async def name_search_start(message: Message, state: FSMContext):
    await state.set_state(SearchStates.waiting_name)
    await message.answer(
        "👤 Введи ФИО для поиска:\n\n"
        "_Например: Иван Иванов или Ivan Ivanov_",
        parse_mode="Markdown"
    )


@router.message(SearchStates.waiting_name)
async def name_search(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 3:
        await message.answer("❌ Введи полное имя (минимум 3 символа).")
        return

    await state.clear()
    msg = await message.answer("⏳ Ищу в открытых источниках...")

    results = await search_by_name(name)
    text = format_name_search(results, name)

    await msg.edit_text(
        text,
        parse_mode="Markdown",
        disable_web_page_preview=True
    )


# Поиск по Email (не работает)
@router.message(F.text == "📧 Найти по Email")
async def email_search_start(message: Message, state: FSMContext):
    await state.set_state(SearchStates.waiting_email)
    await message.answer(
        "📧 Введи email для поиска на GitHub:\n\n"
        "_Найдёт аккаунты где этот email указан публично_",
        parse_mode="Markdown"
    )


@router.message(SearchStates.waiting_email)
async def email_search(message: Message, state: FSMContext):
    email = message.text.strip().lower()
    if "@" not in email or "." not in email:
        await message.answer("❌ Введи корректный email адрес.")
        return

    await state.clear()
    msg = await message.answer("⏳ Ищу на GitHub...")

    results = await search_by_email(email)
    text = format_email_search(results, email)

    await msg.edit_text(
        text,
        parse_mode="Markdown",
        disable_web_page_preview=True
    )


# Inline кнопки: репозитории и активность
@router.callback_query(F.data.startswith("repos:"))
async def show_repos(callback: CallbackQuery):
    username = callback.data.split(":")[1]
    await callback.answer()
    await callback.message.edit_text("⏳ Загружаю репозитории...")

    repos = await get_repos(username)
    stats = analyze_repos(repos)
    text = format_repos(stats, username)

    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=back_to_menu(),
        disable_web_page_preview=False
    )


@router.callback_query(F.data.startswith("activity:"))
async def show_activity(callback: CallbackQuery):
    username = callback.data.split(":")[1]
    await callback.answer()
    await callback.message.edit_text("⏳ Загружаю активность...")

    events = await get_user_events(username)
    activity = analyze_activity(events)
    text = format_activity(activity, username)

    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=back_to_menu()
    )


@router.callback_query(F.data.startswith("ai_analyze:"))
async def show_ai_analysis(callback: CallbackQuery):
    username = callback.data.split(":", 1)[1]
    await callback.answer()
    await callback.message.edit_text(
        "🤖 Анализирую код репозиториев... это может занять до минуты ⏳"
    )

    repos = await get_repos(username)
    analysis = await analyze_code_quality(username, repos)
    text = f"🤖 *AI-анализ кода {username}*\n\n{analysis}"

    try:
        await callback.message.edit_text(
            text,
            parse_mode="Markdown",
            reply_markup=back_to_menu(),
            disable_web_page_preview=True
        )
    except TelegramBadRequest:
        # если ИИ вернул символы, ломающие Markdown-разметку Telegram — шлём без парсинга
        await callback.message.edit_text(
            text,
            reply_markup=back_to_menu(),
            disable_web_page_preview=True
        )


@router.callback_query(F.data == "back_to_menu")
async def back(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text("Выбери действие 👇", reply_markup=None)
    await callback.message.answer("Главное меню:", reply_markup=main_menu())


# Сравнение двух пользователей
@router.message(F.text == "📊 Сравнить двух пользователей")
async def compare_start(message: Message, state: FSMContext):
    await state.set_state(SearchStates.waiting_compare_1)
    await message.answer("⚔️ Введи никнейм *первого* пользователя:", parse_mode="Markdown")


@router.message(SearchStates.waiting_compare_1)
async def compare_user1(message: Message, state: FSMContext):
    username = message.text.strip().lstrip("@")
    await state.update_data(user1=username)
    await state.set_state(SearchStates.waiting_compare_2)
    await message.answer(f"✅ Первый: `{username}`\n\nТеперь введи никнейм *второго*:", parse_mode="Markdown")


@router.message(SearchStates.waiting_compare_2)
async def compare_user2(message: Message, state: FSMContext):
    username2 = message.text.strip().lstrip("@")
    data = await state.get_data()
    username1 = data.get("user1")
    await state.clear()

    msg = await message.answer("⏳ Загружаю данные обоих пользователей...")

    user1 = await get_user(username1)
    user2 = await get_user(username2)

    if not user1:
        await msg.edit_text(f"❌ Пользователь `{username1}` не найден.", parse_mode="Markdown")
        return
    if not user2:
        await msg.edit_text(f"❌ Пользователь `{username2}` не найден.", parse_mode="Markdown")
        return

    repos1 = await get_repos(username1)
    repos2 = await get_repos(username2)
    stats1 = analyze_repos(repos1)
    stats2 = analyze_repos(repos2)

    text = format_compare(user1, stats1, user2, stats2)
    await msg.delete()
    await message.answer(text, parse_mode="Markdown", reply_markup=main_menu())
