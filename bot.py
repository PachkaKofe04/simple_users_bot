import asyncio
import json
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

BOT_TOKEN = "ВСТАВЬ СВОЙ ТОКЕН, КОТОРЫЙ BOT FATHER ДАЕТ ПРИ СОЗДАНИИ БОТА"

DATA_FILE = Path("data.json")


class Form(StatesGroup):
    name = State()
    age = State()
    city = State()


def load_data() -> dict:
    if not DATA_FILE.exists():
        return {}
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def save_data(data: dict) -> None:
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Заполнить анкету")],
            [KeyboardButton(text="Мои данные")],
            [KeyboardButton(text="Удалить данныее обо мне")],
        ],
        resize_keyboard=True,
    )


async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Я простой бот для сбора анкеты.\n\n"
        "Выбирай действие в меню ниже 👇",
        reply_markup=main_menu_keyboard(),
    )


async def start_form(message: Message, state: FSMContext):
    await state.set_state(Form.name)
    await message.answer("Как тебя зовут?")


async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(Form.age)
    await message.answer("Сколько тебе лет?")


async def form_age(message: Message, state: FSMContext):
    text = message.text.strip()
    if not text.isdigit():
        await message.answer("Возраст должен быть числом. Попробуй ещё раз:")
        return

    await state.update_data(age=int(text))
    await state.set_state(Form.city)
    await message.answer("Из какого ты города?")


async def form_city(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    user_data = await state.get_data()
    user_data["city"] = message.text.strip()

    all_data = load_data()
    all_data[user_id] = user_data
    save_data(all_data)

    await state.clear()

    await message.answer(
        "✅ Анкета сохранена!\n\n"
        f"Имя: {user_data['name']}\n"
        f"Возраст: {user_data['age']}\n"
        f"Город: {user_data['city']}\n\n"
        "Теперь ты можешь посмотреть свои данные или удалить их через меню.",
        reply_markup=main_menu_keyboard(),
    )


async def show_info(message: Message):
    user_id = str(message.from_user.id)
    all_data = load_data()
    info = all_data.get(user_id)

    if not info:
        await message.answer(
            "Пока нет сохранённых данных.\n"
            "Нажми «📝 Заполнить анкету», чтобы оставить информацию.",
            reply_markup=main_menu_keyboard(),
        )
        return

    await message.answer(
        "Твои текущие данные:\n\n"
        f"Имя: {info['name']}\n"
        f"Возраст: {info['age']}\n"
        f"Город: {info['city']}",
        reply_markup=main_menu_keyboard(),
    )


async def delete_info(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    all_data = load_data()

    if user_id in all_data:
        del all_data[user_id]
        save_data(all_data)
        await state.clear()
        await message.answer(
            "🗑 Твои данные удалены.\n"
            "Можешь снова заполнить анкету, если захочешь.",
            reply_markup=main_menu_keyboard(),
        )
    else:
        await message.answer(
            "У тебя и так нет сохранённых данных 🙂",
            reply_markup=main_menu_keyboard(),
        )


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("Нужно вставить токен бота в BOT_TOKEN")

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    dp.message.register(cmd_start, CommandStart())
    dp.message.register(start_form, F.text == "Заполнить анкету")
    dp.message.register(show_info, F.text == "Мои данные")
    dp.message.register(delete_info, F.text == "Удалить данные обо мне")

    dp.message.register(form_name, Form.name)
    dp.message.register(form_age, Form.age)
    dp.message.register(form_city, Form.city)

    print("Бот запущен. Ctrl+C чтобы остановить.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
