# main.py — для python-telegram-bot v21.x
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)

TOKEN = "8442461431:AAErZUPFVL7Hg08s3aFszFCP7lU72jlgck8"
MANAGER_ID = 8246873266
MANAGER_USERNAME = "@diplomitkz"  # ссылка для клиента

# цены
PRICE_COLLEGE_OLD = 150_000
PRICE_COLLEGE_NEW = 100_000
PRICE_UNI_OLD = 300_000
PRICE_UNI_NEW = 250_000

# память (in-memory)
state = {}  # state[user_id] = {lang, waiting_topic(bool), topic, institution, diploma_lang, price_old, price_new}

# ---------- HELPERS ----------
def reset_state(user_id: int):
    state[user_id] = {
        "lang": None,
        "waiting_topic": False,
        "topic": None,
        "institution": None,
        "diploma_lang": None,
        "price_old": None,
        "price_new": None
    }

def mk_lang_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")],
        [InlineKeyboardButton("🇰🇿 Қазақша", callback_data="lang_kz")]
    ])

def mk_topic_kb(lang_code):
    # yes/no texts already localized in callback labels
    if lang_code == "kz":
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Иә", callback_data="topic_yes"),
             InlineKeyboardButton("❌ Жоқ", callback_data="topic_no")]
        ])
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Да", callback_data="topic_yes"),
         InlineKeyboardButton("❌ Нет", callback_data="topic_no")]
    ])

def mk_institution_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏫 Колледж", callback_data="inst_college"),
         InlineKeyboardButton("🎓 Университет", callback_data="inst_university")]
    ])

def mk_diploma_kb(lang_code):
    if lang_code == "kz":
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("Қазақша", callback_data="diploma_kz"),
             InlineKeyboardButton("Орысша", callback_data="diploma_ru")]
        ])
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Казахский", callback_data="diploma_kz"),
         InlineKeyboardButton("Русский", callback_data="diploma_ru")]
    ])

def mk_confirm_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Оформить заказ", callback_data="confirm_order")],
        [InlineKeyboardButton("🔄 Начать заново", callback_data="restart")]
    ])

def mk_client_buttons():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💬 Написать менеджеру", url=f"https://t.me/{MANAGER_USERNAME.lstrip('@')}")],
        [InlineKeyboardButton("🔄 Начать заново", callback_data="restart")]
    ])

# ---------- HANDLERS ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    reset_state(user_id)
    await update.message.reply_text(
        "Здравствуйте! / Сәлеметсіз бе!\n\nВыберите язык / Тілді таңдаңыз:",
        reply_markup=mk_lang_kb()
    )

async def lang_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang_code = query.data.split("_")[1]  # 'ru' or 'kz'
    if user_id not in state:
        reset_state(user_id)
    state[user_id]["lang"] = lang_code
    # ask about topic
    if lang_code == "kz":
        await query.edit_message_text("🎓 Сізде диплом жұмысының тақырыбы бар ма?", reply_markup=mk_topic_kb("kz"))
    else:
        await query.edit_message_text("🎓 У вас уже есть тема дипломной работы?", reply_markup=mk_topic_kb("ru"))

async def topic_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    if user_id not in state:
        reset_state(user_id)
    # callbacks: topic_yes / topic_no
    if query.data == "topic_yes":
        state[user_id]["waiting_topic"] = True
        lang = state[user_id]["lang"]
        if lang == "kz":
            await query.edit_message_text("✍️ Жазыңыз: диплом жұмысының тақырыбы")
        else:
            await query.edit_message_text("✍️ Напишите тему вашей дипломной работы:")
    else:
        # no topic
        state[user_id]["topic"] = "нет"
        state[user_id]["waiting_topic"] = False
        # proceed to institution
        lang = state[user_id]["lang"]
        if lang == "kz":
            await query.edit_message_text("🏫 Оқу орнын таңдаңыз:", reply_markup=mk_institution_kb())
        else:
            await query.edit_message_text("🏫 Выберите учебное заведение:", reply_markup=mk_institution_kb())

async def topic_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text.strip()
    if user_id not in state:
        return
    if not state[user_id].get("waiting_topic"):
        return
    # Save topic and continue
    state[user_id]["topic"] = text
    state[user_id]["waiting_topic"] = False
    lang = state[user_id]["lang"]
    if lang == "kz":
        await update.message.reply_text("🏫 Оқу орнын таңдаңыз:", reply_markup=mk_institution_kb())
    else:
        await update.message.reply_text("🏫 Выберите учебное заведение:", reply_markup=mk_institution_kb())

async def institution_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    if user_id not in state:
        reset_state(user_id)
    choice = query.data.split("_")[1]  # college or university
    if choice == "college":
        state[user_id]["institution"] = "Колледж"
        state[user_id]["price_old"] = PRICE_COLLEGE_OLD
        state[user_id]["price_new"] = PRICE_COLLEGE_NEW
    else:
        state[user_id]["institution"] = "Университет"
        state[user_id]["price_old"] = PRICE_UNI_OLD
        state[user_id]["price_new"] = PRICE_UNI_NEW
    lang = state[user_id]["lang"]
    # ask diploma language
    if lang == "kz":
        await query.edit_message_text("📖 Диплом тілі:", reply_markup=mk_diploma_kb("kz"))
    else:
        await query.edit_message_text("📖 Язык дипломной работы:", reply_markup=mk_diploma_kb("ru"))

async def diploma_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    if user_id not in state:
        reset_state(user_id)
    code = query.data.split("_")[1]  # kz or ru
    state[user_id]["diploma_lang"] = "Казахский" if code == "kz" else "Русский"
    # show summary with prices and confirm button
    inst = state[user_id].get("institution", "—")
    topic = state[user_id].get("topic", "—")
    old = state[user_id].get("price_old", "—")
    new = state[user_id].get("price_new", "—")
    lang = state[user_id]["lang"]
    if lang == "kz":
        text = (
            f"📄 Сводка:\n\n"
            f"🏫 Оқу орны: {inst}\n"
            f"📚 Тақырыбы: {topic}\n"
            f"🈯 Диплом тілі: {state[user_id]['diploma_lang']}\n\n"
            f"💰 Баға: ~{old:,}~ ➝ <b>{new:,} ₸</b>\n\n"
            "📩 Түймені басып, тапсырысты растаңыз."
        )
    else:
        text = (
            f"📄 Сводка:\n\n"
            f"🏫 Учебное заведение: {inst}\n"
            f"📚 Тема: {topic}\n"
            f"🈯 Язык диплома: {state[user_id]['diploma_lang']}\n\n"
            f"💰 Цена: ~{old:,}~ ➝ <b>{new:,} ₸</b>\n\n"
            "📩 Нажмите кнопку, чтобы оформить заказ."
        )
    # use HTML parse to keep bold price
    await query.edit_message_text(text, reply_markup=mk_confirm_kb(), parse_mode="HTML")

async def confirm_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    user_id = user.id
    if user_id not in state:
        reset_state(user_id)
    data = state[user_id]

    # prepare client link for manager: use username if exists, else tg://user?id=
    if user.username:
        client_url = f"https://t.me/{user.username}"
        client_display = f"@{user.username}"
        manager_kb = InlineKeyboardMarkup([[InlineKeyboardButton("✉️ Ответить клиенту", url=client_url)]])
    else:
        client_url = f"tg://user?id={user_id}"
        client_display = f"id:{user_id}"
        manager_kb = InlineKeyboardMarkup([[InlineKeyboardButton("✉️ Открыть чат", url=client_url)]])

    manager_text = (
        f"📥 *Новый заказ*\n\n"
        f"👤 Клиент: {user.full_name or client_display}\n"
        f"🔗 {client_display}\n"
        f"🆔 {user_id}\n\n"
        f"📚 Тема: {data.get('topic','нет')}\n"
        f"🏫 Уч. заведение: {data.get('institution','—')}\n"
        f"🈯 Язык диплома: {data.get('diploma_lang','—')}\n"
        f"💰 Итоговая цена: {data.get('price_new','—'):,} ₸"
    )
    # send manager
    await context.bot.send_message(chat_id=MANAGER_ID, text=manager_text, reply_markup=manager_kb, parse_mode="Markdown")

    # send client confirmation with manager link (by username) and restart
    client_msg = (
        "✅ Ваш заказ принят! Менеджер скоро свяжется с вами.\n\n"
        f"Если у вас закрытый профиль — напишите менеджеру сами: {MANAGER_USERNAME}"
    )
    await query.edit_message_text(client_msg, reply_markup=mk_client_buttons())

async def restart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    reset_state(user_id)
    # send language buttons again
    await query.edit_message_text("✅ Сброшено. Выберите язык / Тілді таңдаңыз:", reply_markup=mk_lang_kb())

# ---------- main ----------
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(lang_choice, pattern="^lang_"))
    app.add_handler(CallbackQueryHandler(topic_answer, pattern="^topic_"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, topic_message))
    app.add_handler(CallbackQueryHandler(institution_choice, pattern="^inst_"))
    app.add_handler(CallbackQueryHandler(diploma_choice, pattern="^diploma_"))
    app.add_handler(CallbackQueryHandler(confirm_order, pattern="^confirm_order$"))
    app.add_handler(CallbackQueryHandler(restart, pattern="^restart$"))

    print("Bot started")
    app.run_polling()

if __name__ == "__main__":
    main()
