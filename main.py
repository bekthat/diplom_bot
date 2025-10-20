import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# 🔑 Токен и ID менеджера
BOT_TOKEN = "8442461431:AAErZUPFVL7Hg08s3aFszFCP7lU72jlgck8"
MANAGER_ID = 968252978

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

# 🧠 Хранилище данных пользователей
user_data = {}

# 💰 Цены
PRICE_COLLEGE_OLD = 150_000
PRICE_COLLEGE_NEW = 100_000
PRICE_UNI_OLD = 300_000
PRICE_UNI_NEW = 250_000

# 👤 username менеджера (если есть)
MANAGER_USERNAME = "begzat_doc"  # 👉 укажи username менеджера без @ (или оставь пустым "" если нет)


# 🔄 Функция сброса данных
def reset_user_data(user_id):
    user_data[user_id] = {
        "lang": None,
        "topic": None,
        "institution": None,
        "discount_price": None
    }


# 🚀 Старт
@dp.message(CommandStart())
async def start(message: types.Message):
    user_id = message.from_user.id
    reset_user_data(user_id)

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇰🇿 Қазақша", callback_data="lang_kz")],
        [InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru")],
    ])
    await message.answer("🈯 Выберите язык дипломной работы:", reply_markup=kb)


# 🈯 Выбор языка
@dp.callback_query(F.data.startswith("lang_"))
async def set_lang(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    lang = "Казахский" if callback.data == "lang_kz" else "Русский"
    user_data[user_id]["lang"] = lang

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏫 Колледж", callback_data="inst_college")],
        [InlineKeyboardButton(text="🎓 Университет", callback_data="inst_university")],
        [InlineKeyboardButton(text="🔄 Начать заново", callback_data="restart")]
    ])
    await callback.message.edit_text(f"✅ Язык дипломной работы: <b>{lang}</b>\n\nТеперь выберите учебное заведение:", reply_markup=kb)


# 🏫 Выбор заведения
@dp.callback_query(F.data.startswith("inst_"))
async def set_institution(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if callback.data == "inst_college":
        user_data[user_id]["institution"] = "Колледж"
        user_data[user_id]["discount_price"] = PRICE_COLLEGE_NEW
        price_text = f"<s>{PRICE_COLLEGE_OLD} ₸</s> ➝ <b>{PRICE_COLLEGE_NEW} ₸</b>"
    else:
        user_data[user_id]["institution"] = "Университет"
        user_data[user_id]["discount_price"] = PRICE_UNI_NEW
        price_text = f"<s>{PRICE_UNI_OLD} ₸</s> ➝ <b>{PRICE_UNI_NEW} ₸</b>"

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да", callback_data="topic_yes")],
        [InlineKeyboardButton(text="❌ Нет", callback_data="topic_no")],
        [InlineKeyboardButton(text="🔄 Начать заново", callback_data="restart")]
    ])

    await callback.message.edit_text(
        f"🏫 Вы выбрали: <b>{user_data[user_id]['institution']}</b>\n"
        f"💰 Ваша цена со скидкой: {price_text}\n\n"
        f"📚 У вас уже есть тема дипломной работы?",
        reply_markup=kb
    )


# 📚 Есть тема диплома
@dp.callback_query(F.data == "topic_yes")
async def topic_yes(callback: types.CallbackQuery):
    await callback.message.answer(
        "✍️ Введите тему дипломной работы:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Начать заново", callback_data="restart")]
        ])
    )
    dp.message.register(save_topic, F.text)


# 📚 Нет темы диплома
@dp.callback_query(F.data == "topic_no")
async def topic_no(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    user_data[user_id]["topic"] = "нет"
    await send_to_manager(user_id)
    await send_client_success(callback.message)


# 💾 Сохранение темы
async def save_topic(message: types.Message):
    user_id = message.from_user.id
    user_data[user_id]["topic"] = message.text
    await send_to_manager(user_id)
    await send_client_success(message)


# 📩 Отправка данных менеджеру
async def send_to_manager(user_id):
    data = user_data[user_id]
    chat = await bot.get_chat(user_id)

    # 📎 Ссылка на клиента
    if chat.username:
        name_link = f'<a href="https://t.me/{chat.username}">{chat.full_name}</a>'
    else:
        search_name = chat.full_name.replace(" ", "%20")
        name_link = f'<a href="https://t.me/share/url?url={search_name}">{chat.full_name}</a>'

    text = (
        f"📩 <b>Новый заказ!</b>\n"
        f"👤 Клиент: {name_link}\n"
        f"🏫 Учебное заведение: {data['institution']}\n"
        f"🈯 Язык диплома: {data['lang']}\n"
        f"📚 Тема дипломной работы: {data['topic']}\n"
        f"💰 Стоимость (со скидкой): <b>{data['discount_price']} ₸</b>"
    )
    await bot.send_message(MANAGER_ID, text, disable_web_page_preview=True)


# 📤 Сообщение клиенту после оформления
async def send_client_success(message):
    # 📎 Ссылка на менеджера
    if MANAGER_USERNAME:
        manager_link = f"https://t.me/{MANAGER_USERNAME}"
    else:
        manager_link = f"https://t.me/{MANAGER_ID}"

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Написать менеджеру", url=manager_link)],
        [InlineKeyboardButton(text="🔄 Начать заново", callback_data="restart")]
    ])

    await message.answer(
        "✅ Спасибо! Ваш заказ отправлен менеджеру.\n"
        "Если у вас остались вопросы, вы можете написать менеджеру 👇",
        reply_markup=kb
    )


# 🔄 Перезапуск через кнопку
@dp.callback_query(F.data == "restart")
async def restart(callback: types.CallbackQuery):
    reset_user_data(callback.from_user.id)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇰🇿 Қазақша", callback_data="lang_kz")],
        [InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru")],
    ])
    await callback.message.edit_text("🈯 Выберите язык дипломной работы:", reply_markup=kb)


# ▶️ Запуск бота
async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
