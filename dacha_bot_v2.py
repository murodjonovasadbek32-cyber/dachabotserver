# -*- coding: utf-8 -*-
"""
Dacha mehmonlar fikr-mulohaza boti — V2 (yangilangan versiya)
================================================================

YANGILIKLAR:
- Telefon raqam: qo'lda yozilmaydi, "Raqamni yuborish" tugmasi orqali
  Telegramning o'zidan avtomatik olinadi.
- Sanalar (kirish/chiqish): bosiladigan kalendar oynasi orqali tanlanadi.
- Valyuta avval tanlanadi, keyin summasi yoziladi.
- Yangi savollar: tozalik bahosi, xodimlar munosabati, eng yoqqan narsa,
  qo'shimcha taklif.

O'RNATISH:
    pip install python-telegram-bot --upgrade

ISHGA TUSHIRISH:
    python3 dacha_bot_v2.py
"""

import csv
import os
import calendar as pycalendar
import logging
from datetime import datetime

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    KeyboardButton,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ----------------------------------------------------------------------
# SOZLAMALAR
# ----------------------------------------------------------------------
BOT_TOKEN = "8918183982:AAGbqDFbgPBo97b2uHpI8Dzr4DxfhgMoi3Y"
ADMIN_CHAT_ID = -5358646860  # mijozlar javoblari tushadigan guruh ID'si
INSTAGRAM_URL = "https://www.instagram.com/villagetu1?igsh=bmwwdmNvdHBqNXIx&utm_source=qr"
RESPONSES_CSV = "javoblar.csv"

# ----------------------------------------------------------------------
# HOLATLAR
# ----------------------------------------------------------------------
(
    LANG, NAME, PHONE,
    CHECKIN_CAL, CHECKOUT_CAL,
    CURRENCY, PRICE,
    IMPRESSION,
    CLEAN_RATING, STAFF_RATING, RATING,
    PHOTO,
    PROBLEM_YN, PROBLEM_DESC,
    RETURN_YN, RETURN_REASON,
    RECOMMEND_YN, RECOMMEND_REASON,
    FAVORITE, SUGGESTION,
    SOURCE, INSTAGRAM,
) = range(22)

# ----------------------------------------------------------------------
# MATNLAR (UZ / RU)
# ----------------------------------------------------------------------
T = {
    "uz": {
        "name": "Ismingiz va familiyangizni kiriting:",
        "phone_prompt": "Aloqa uchun raqamingizni yuboring (tugmani bosing 👇):",
        "phone_btn": "📱 Raqamni yuborish",
        "checkin": "Qaysi sanada kirdingiz? Kalendardan tanlang 👇",
        "checkout": "Qaysi sanada chiqdingiz? Kalendardan tanlang 👇",
        "currency": "Qaysi valyutada to'ladingiz?",
        "price": "Endi summasini kiriting (faqat raqam, masalan: 500000):",
        "impression": "Dacha haqida taassurotingizni yozing:",
        "clean_rating": "🧹 Tozalikni qanday baholaysiz?",
        "staff_rating": "🙋 Xodimlar munosabatini qanday baholaysiz?",
        "rating": "⭐ Umumiy bahoni tanlang:",
        "photo": "Rasm yuborishni istaysizmi? Xohlasangiz yuboring, xohlamasangiz tugmani bosing.",
        "problem_yn": "Dam olish davomida biror muammo bo'ldimi?",
        "problem_desc": "Iltimos, muammoni qisqacha tasvirlab bering:",
        "return_yn": "Yana kelishni xohlaysizmi?",
        "return_reason": "Nima uchun kelishni xohlamayapsiz? (qisqacha yozing)",
        "recommend_yn": "Do'stlaringizga tavsiya qilasizmi?",
        "recommend_reason": "Nima yoqmadi? (qisqacha yozing)",
        "favorite": "🎯 Dachada eng ko'p nima yoqdi?",
        "suggestion": "💡 Yana nima qo'shishni tavsiya qilasiz? (yozing yoki o'tkazib yuboring)",
        "source": "Bizni qayerdan bilib oldingiz?",
        "instagram": "Bizning Instagram sahifamizga obuna bo'ling:",
        "skip": "O'tkazib yuborish",
        "yes": "Ha ✅",
        "no": "Yo'q ❌",
        "som": "So'm",
        "dollar": "Dollar",
        "subscribed": "Obuna bo'ldim ✅",
        "src_instagram": "Instagram",
        "src_friends": "Do'stlar",
        "src_google": "Google",
        "src_other": "Boshqa",
        "fav_pool": "🏊 Basseyn/hovuz",
        "fav_bbq": "🍖 Mangal/oshxona",
        "fav_nature": "🌳 Tabiat/manzara",
        "fav_playground": "🎪 O'yin maydonchasi",
        "fav_quiet": "🌙 Osoyishtalik",
        "fav_other": "✨ Boshqa",
        "thanks": "Rahmat! Fikringiz biz uchun juda muhim. Yana kutamiz! 🏡",
        "months": ["Yanvar","Fevral","Mart","Aprel","May","Iyun","Iyul","Avgust","Sentabr","Oktabr","Noyabr","Dekabr"],
        "weekdays": ["Du","Se","Ch","Pa","Ju","Sh","Ya"],
    },
    "ru": {
        "name": "Введите ваше имя и фамилию:",
        "phone_prompt": "Отправьте номер телефона для связи (нажмите кнопку 👇):",
        "phone_btn": "📱 Отправить номер",
        "checkin": "Какого числа заехали? Выберите в календаре 👇",
        "checkout": "Какого числа выехали? Выберите в календаре 👇",
        "currency": "В какой валюте оплатили?",
        "price": "Теперь введите сумму (только цифры, например: 500000):",
        "impression": "Напишите ваше впечатление о даче:",
        "clean_rating": "🧹 Как оцениваете чистоту?",
        "staff_rating": "🙋 Как оцениваете отношение персонала?",
        "rating": "⭐ Выберите общую оценку:",
        "photo": "Хотите отправить фото? Если да — отправьте, если нет — нажмите кнопку.",
        "problem_yn": "Были ли какие-то проблемы во время отдыха?",
        "problem_desc": "Пожалуйста, кратко опишите проблему:",
        "return_yn": "Хотите приехать снова?",
        "return_reason": "Почему не хотите вернуться? (кратко напишите)",
        "recommend_yn": "Порекомендуете друзьям?",
        "recommend_reason": "Что не понравилось? (кратко напишите)",
        "favorite": "🎯 Что понравилось больше всего?",
        "suggestion": "💡 Что бы вы посоветовали добавить? (напишите или пропустите)",
        "source": "Откуда вы о нас узнали?",
        "instagram": "Подпишитесь на наш Instagram:",
        "skip": "Пропустить",
        "yes": "Да ✅",
        "no": "Нет ❌",
        "som": "Сум",
        "dollar": "Доллар",
        "subscribed": "Я подписался ✅",
        "src_instagram": "Instagram",
        "src_friends": "Друзья",
        "src_google": "Google",
        "src_other": "Другое",
        "fav_pool": "🏊 Бассейн",
        "fav_bbq": "🍖 Мангал/кухня",
        "fav_nature": "🌳 Природа/вид",
        "fav_playground": "🎪 Детская площадка",
        "fav_quiet": "🌙 Спокойствие",
        "fav_other": "✨ Другое",
        "thanks": "Спасибо! Ваше мнение очень важно для нас. Ждём снова! 🏡",
        "months": ["Январь","Февраль","Март","Апрель","Май","Июнь","Июль","Август","Сентябрь","Октябрь","Ноябрь","Декабрь"],
        "weekdays": ["Пн","Вт","Ср","Чт","Пт","Сб","Вс"],
    },
}


def kb(pairs, cols=2):
    row, rows = [], []
    for i, (text, data) in enumerate(pairs, 1):
        row.append(InlineKeyboardButton(text, callback_data=data))
        if i % cols == 0:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return InlineKeyboardMarkup(rows)


def build_calendar(lang, year, month, prefix):
    """prefix: 'in' yoki 'out' -- checkin/checkout kalendarlarini ajratish uchun"""
    months = T[lang]["months"]
    weekdays = T[lang]["weekdays"]

    header = [
        InlineKeyboardButton("«", callback_data=f"{prefix}_nav_{year}_{month-1 if month>1 else 12}_{year-1 if month==1 else year}"),
        InlineKeyboardButton(f"{months[month-1]} {year}", callback_data=f"{prefix}_ignore"),
        InlineKeyboardButton("»", callback_data=f"{prefix}_nav_{year}_{month+1 if month<12 else 1}_{year+1 if month==12 else year}"),
    ]
    rows = [header]

    wd_row = [InlineKeyboardButton(w, callback_data=f"{prefix}_ignore") for w in weekdays]
    rows.append(wd_row)

    month_days = pycalendar.Calendar(firstweekday=0).monthdayscalendar(year, month)
    for week in month_days:
        row = []
        for day in week:
            if day == 0:
                row.append(InlineKeyboardButton(" ", callback_data=f"{prefix}_ignore"))
            else:
                row.append(InlineKeyboardButton(str(day), callback_data=f"{prefix}_day_{year}_{month}_{day}"))
        rows.append(row)

    return InlineKeyboardMarkup(rows)


def ensure_csv():
    if not os.path.exists(RESPONSES_CSV):
        with open(RESPONSES_CSV, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow([
                "sana_vaqt", "til", "ism_familya", "telefon", "kirgan_sana",
                "chiqqan_sana", "valyuta", "narx", "taassurot",
                "tozalik_bahosi", "xodimlar_bahosi", "umumiy_baho",
                "rasm_bormi", "muammo_bormi", "muammo_izoh", "qayta_keladimi",
                "qaytmaslik_sababi", "tavsiya_qiladimi", "tavsiya_yoq_sababi",
                "eng_yoqqan", "taklif", "manba", "instagram_obuna",
            ])


# ----------------------------------------------------------------------
# HANDLERLAR
# ----------------------------------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    keyboard = kb([("🇺🇿 O'zbek", "lang_uz"), ("🇷🇺 Русский", "lang_ru")])
    await update.message.reply_text("Tilni tanlang / Выберите язык:", reply_markup=keyboard)
    return LANG


async def lang_chosen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = "uz" if q.data == "lang_uz" else "ru"
    context.user_data["lang"] = lang
    await q.edit_message_text(T[lang]["name"])
    return NAME


async def got_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data["lang"]
    context.user_data["name"] = update.message.text
    contact_btn = KeyboardButton(T[lang]["phone_btn"], request_contact=True)
    keyboard = ReplyKeyboardMarkup([[contact_btn]], resize_keyboard=True, one_time_keyboard=True)
    await update.message.reply_text(T[lang]["phone_prompt"], reply_markup=keyboard)
    return PHONE


async def got_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data["lang"]
    if update.message.contact:
        context.user_data["phone"] = update.message.contact.phone_number
    else:
        context.user_data["phone"] = update.message.text  # zaxira variant
    now = datetime.now()
    await update.message.reply_text(
        T[lang]["checkin"],
        reply_markup=ReplyKeyboardRemove(),
    )
    await update.message.reply_text(
        f"{T[lang]['months'][now.month-1]} {now.year}",
        reply_markup=build_calendar(lang, now.year, now.month, "in"),
    )
    return CHECKIN_CAL


async def checkin_calendar_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    data = q.data

    if data == "in_ignore":
        return CHECKIN_CAL

    if data.startswith("in_nav_"):
        _, _, year, month, real_year = data.split("_")
        await q.edit_message_reply_markup(build_calendar(lang, int(real_year), int(month), "in"))
        return CHECKIN_CAL

    if data.startswith("in_day_"):
        _, _, year, month, day = data.split("_")
        context.user_data["checkin"] = f"{int(day):02d}.{int(month):02d}.{year}"
        now = datetime.now()
        await q.edit_message_text(
            f"✅ Kirish sanasi: {context.user_data['checkin']}\n\n{T[lang]['checkout']}"
        )
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f"{T[lang]['months'][now.month-1]} {now.year}",
            reply_markup=build_calendar(lang, now.year, now.month, "out"),
        )
        return CHECKOUT_CAL


async def checkout_calendar_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    data = q.data

    if data == "out_ignore":
        return CHECKOUT_CAL

    if data.startswith("out_nav_"):
        _, _, year, month, real_year = data.split("_")
        await q.edit_message_reply_markup(build_calendar(lang, int(real_year), int(month), "out"))
        return CHECKOUT_CAL

    if data.startswith("out_day_"):
        _, _, year, month, day = data.split("_")
        context.user_data["checkout"] = f"{int(day):02d}.{int(month):02d}.{year}"
        keyboard = kb([(T[lang]["som"], "cur_som"), (T[lang]["dollar"], "cur_usd")])
        await q.edit_message_text(
            f"✅ Chiqish sanasi: {context.user_data['checkout']}\n\n{T[lang]['currency']}",
            reply_markup=keyboard,
        )
        return CURRENCY


async def got_currency(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    context.user_data["currency"] = T[lang]["som"] if q.data == "cur_som" else T[lang]["dollar"]
    await q.edit_message_text(T[lang]["price"])
    return PRICE


async def got_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data["lang"]
    context.user_data["price"] = update.message.text
    await update.message.reply_text(T[lang]["impression"])
    return IMPRESSION


async def got_impression(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data["lang"]
    context.user_data["impression"] = update.message.text
    keyboard = kb([(f"{n}⭐", f"clean_{n}") for n in range(1, 6)], cols=5)
    await update.message.reply_text(T[lang]["clean_rating"], reply_markup=keyboard)
    return CLEAN_RATING


async def got_clean_rating(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    context.user_data["clean_rating"] = q.data.split("_")[1]
    keyboard = kb([(f"{n}⭐", f"staff_{n}") for n in range(1, 6)], cols=5)
    await q.edit_message_text(T[lang]["staff_rating"], reply_markup=keyboard)
    return STAFF_RATING


async def got_staff_rating(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    context.user_data["staff_rating"] = q.data.split("_")[1]
    keyboard = kb([(f"{n}⭐", f"rate_{n}") for n in range(1, 6)], cols=5)
    await q.edit_message_text(T[lang]["rating"], reply_markup=keyboard)
    return RATING


async def got_rating(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    context.user_data["rating"] = q.data.split("_")[1]
    keyboard = kb([(T[lang]["skip"], "photo_skip")], cols=1)
    await q.edit_message_text(T[lang]["photo"], reply_markup=keyboard)
    return PHOTO


async def got_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data["lang"]
    context.user_data["photo"] = T[lang]["yes"]
    keyboard = kb([(T[lang]["yes"], "prob_yes"), (T[lang]["no"], "prob_no")])
    await update.message.reply_text(T[lang]["problem_yn"], reply_markup=keyboard)
    return PROBLEM_YN


async def skip_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    context.user_data["photo"] = T[lang]["no"]
    keyboard = kb([(T[lang]["yes"], "prob_yes"), (T[lang]["no"], "prob_no")])
    await q.edit_message_text(T[lang]["problem_yn"], reply_markup=keyboard)
    return PROBLEM_YN


async def problem_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    if q.data == "prob_yes":
        context.user_data["problem_yn"] = T[lang]["yes"]
        await q.edit_message_text(T[lang]["problem_desc"])
        return PROBLEM_DESC
    context.user_data["problem_yn"] = T[lang]["no"]
    context.user_data["problem_desc"] = "-"
    keyboard = kb([(T[lang]["yes"], "ret_yes"), (T[lang]["no"], "ret_no")])
    await q.edit_message_text(T[lang]["return_yn"], reply_markup=keyboard)
    return RETURN_YN


async def problem_desc_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data["lang"]
    context.user_data["problem_desc"] = update.message.text
    keyboard = kb([(T[lang]["yes"], "ret_yes"), (T[lang]["no"], "ret_no")])
    await update.message.reply_text(T[lang]["return_yn"], reply_markup=keyboard)
    return RETURN_YN


async def return_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    if q.data == "ret_no":
        context.user_data["return_yn"] = T[lang]["no"]
        await q.edit_message_text(T[lang]["return_reason"])
        return RETURN_REASON
    context.user_data["return_yn"] = T[lang]["yes"]
    context.user_data["return_reason"] = "-"
    keyboard = kb([(T[lang]["yes"], "rec_yes"), (T[lang]["no"], "rec_no")])
    await q.edit_message_text(T[lang]["recommend_yn"], reply_markup=keyboard)
    return RECOMMEND_YN


async def return_reason_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data["lang"]
    context.user_data["return_reason"] = update.message.text
    keyboard = kb([(T[lang]["yes"], "rec_yes"), (T[lang]["no"], "rec_no")])
    await update.message.reply_text(T[lang]["recommend_yn"], reply_markup=keyboard)
    return RECOMMEND_YN


async def recommend_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    if q.data == "rec_no":
        context.user_data["recommend_yn"] = T[lang]["no"]
        await q.edit_message_text(T[lang]["recommend_reason"])
        return RECOMMEND_REASON
    context.user_data["recommend_yn"] = T[lang]["yes"]
    context.user_data["recommend_reason"] = "-"
    return await ask_favorite(q, lang, edit=True)


async def recommend_reason_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data["lang"]
    context.user_data["recommend_reason"] = update.message.text
    return await ask_favorite(update.message, lang, edit=False)


async def ask_favorite(msg_or_query, lang, edit):
    keyboard = kb([
        (T[lang]["fav_pool"], "fav_pool"),
        (T[lang]["fav_bbq"], "fav_bbq"),
        (T[lang]["fav_nature"], "fav_nature"),
        (T[lang]["fav_playground"], "fav_playground"),
        (T[lang]["fav_quiet"], "fav_quiet"),
        (T[lang]["fav_other"], "fav_other"),
    ])
    if edit:
        await msg_or_query.edit_message_text(T[lang]["favorite"], reply_markup=keyboard)
    else:
        await msg_or_query.reply_text(T[lang]["favorite"], reply_markup=keyboard)
    return FAVORITE


async def favorite_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    context.user_data["favorite"] = T[lang][q.data]
    keyboard = kb([(T[lang]["skip"], "sugg_skip")], cols=1)
    await q.edit_message_text(T[lang]["suggestion"], reply_markup=keyboard)
    return SUGGESTION


async def suggestion_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data["lang"]
    context.user_data["suggestion"] = update.message.text
    return await ask_source(update.message, lang, edit=False)


async def suggestion_skip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    context.user_data["suggestion"] = "-"
    return await ask_source(q, lang, edit=True)


async def ask_source(msg_or_query, lang, edit):
    keyboard = kb([
        (T[lang]["src_instagram"], "src_instagram"),
        (T[lang]["src_friends"], "src_friends"),
        (T[lang]["src_google"], "src_google"),
        (T[lang]["src_other"], "src_other"),
    ])
    if edit:
        await msg_or_query.edit_message_text(T[lang]["source"], reply_markup=keyboard)
    else:
        await msg_or_query.reply_text(T[lang]["source"], reply_markup=keyboard)
    return SOURCE


async def source_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    context.user_data["source"] = T[lang][q.data]
    keyboard = kb([(T[lang]["subscribed"], "ig_done")], cols=1)
    text = f"{T[lang]['instagram']}\n{INSTAGRAM_URL}"
    await q.edit_message_text(text, reply_markup=keyboard)
    return INSTAGRAM


async def instagram_done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = context.user_data["lang"]
    context.user_data["instagram"] = T[lang]["yes"]
    await q.edit_message_text(T[lang]["thanks"])
    await save_and_notify(context)
    return ConversationHandler.END


async def save_and_notify(context: ContextTypes.DEFAULT_TYPE):
    d = context.user_data
    ensure_csv()
    with open(RESPONSES_CSV, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            d.get("lang"), d.get("name"), d.get("phone"), d.get("checkin"),
            d.get("checkout"), d.get("currency"), d.get("price"), d.get("impression"),
            d.get("clean_rating"), d.get("staff_rating"), d.get("rating"),
            d.get("photo"), d.get("problem_yn"), d.get("problem_desc"),
            d.get("return_yn"), d.get("return_reason"), d.get("recommend_yn"),
            d.get("recommend_reason"), d.get("favorite"), d.get("suggestion"),
            d.get("source"), d.get("instagram"),
        ])

    if ADMIN_CHAT_ID:
        summary = (
            f"🆕 Yangi fikr-mulohaza!\n\n"
            f"👤 {d.get('name')}\n"
            f"📞 {d.get('phone')}\n"
            f"📅 {d.get('checkin')} — {d.get('checkout')}\n"
            f"💵 {d.get('price')} {d.get('currency')}\n"
            f"🧹 Tozalik: {d.get('clean_rating')}⭐  🙋 Xodimlar: {d.get('staff_rating')}⭐  ⭐ Umumiy: {d.get('rating')}⭐\n"
            f"📝 Taassurot: {d.get('impression')}\n"
            f"⚠️ Muammo: {d.get('problem_yn')} — {d.get('problem_desc')}\n"
            f"🔁 Qaytadimi: {d.get('return_yn')} — {d.get('return_reason')}\n"
            f"👍 Tavsiya: {d.get('recommend_yn')} — {d.get('recommend_reason')}\n"
            f"🎯 Eng yoqqani: {d.get('favorite')}\n"
            f"💡 Taklif: {d.get('suggestion')}\n"
            f"📣 Manba: {d.get('source')}\n"
        )
        try:
            await context.bot.send_message(chat_id=ADMIN_CHAT_ID, text=summary)
        except Exception as e:
            logger.warning(f"Adminga xabar yuborilmadi: {e}")


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Bekor qilindi. Qayta boshlash uchun /start bosing.",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ConversationHandler.END


def main():
    ensure_csv()
    app = Application.builder().token(BOT_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        allow_reentry=True,
        states={
            LANG: [CallbackQueryHandler(lang_chosen, pattern="^lang_")],
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, got_name)],
            PHONE: [MessageHandler(filters.CONTACT | (filters.TEXT & ~filters.COMMAND), got_phone)],
            CHECKIN_CAL: [CallbackQueryHandler(checkin_calendar_handler, pattern="^in_")],
            CHECKOUT_CAL: [CallbackQueryHandler(checkout_calendar_handler, pattern="^out_")],
            CURRENCY: [CallbackQueryHandler(got_currency, pattern="^cur_")],
            PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, got_price)],
            IMPRESSION: [MessageHandler(filters.TEXT & ~filters.COMMAND, got_impression)],
            CLEAN_RATING: [CallbackQueryHandler(got_clean_rating, pattern="^clean_")],
            STAFF_RATING: [CallbackQueryHandler(got_staff_rating, pattern="^staff_")],
            RATING: [CallbackQueryHandler(got_rating, pattern="^rate_")],
            PHOTO: [
                MessageHandler(filters.PHOTO, got_photo),
                CallbackQueryHandler(skip_photo, pattern="^photo_skip$"),
            ],
            PROBLEM_YN: [CallbackQueryHandler(problem_choice, pattern="^prob_")],
            PROBLEM_DESC: [MessageHandler(filters.TEXT & ~filters.COMMAND, problem_desc_text)],
            RETURN_YN: [CallbackQueryHandler(return_choice, pattern="^ret_")],
            RETURN_REASON: [MessageHandler(filters.TEXT & ~filters.COMMAND, return_reason_text)],
            RECOMMEND_YN: [CallbackQueryHandler(recommend_choice, pattern="^rec_")],
            RECOMMEND_REASON: [MessageHandler(filters.TEXT & ~filters.COMMAND, recommend_reason_text)],
            FAVORITE: [CallbackQueryHandler(favorite_choice, pattern="^fav_")],
            SUGGESTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, suggestion_text),
                CallbackQueryHandler(suggestion_skip, pattern="^sugg_skip$"),
            ],
            SOURCE: [CallbackQueryHandler(source_choice, pattern="^src_")],
            INSTAGRAM: [CallbackQueryHandler(instagram_done, pattern="^ig_done$")],
        },
        fallbacks=[CommandHandler("cancel", cancel), CommandHandler("start", start)],
    )

    app.add_handler(conv)
    logger.info("Bot ishga tushdi...")
    app.run_polling()


if __name__ == "__main__":
    main()
