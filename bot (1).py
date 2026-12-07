import os
import re
import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    Message
)
from deep_translator import GoogleTranslator
from langdetect import detect, LangDetectException

TOKEN = os.getenv("BOT_TOKEN", "6672241502:AAEM1aQZ0FZPZPlXLTK9iyxx3hqqtfTwcgE")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

PATTERNS = [
    (r"^с русского на английский[:\s]*", "ru", "en"),
    (r"^с английского на русский[:\s]*", "en", "ru"),
    (r"^ru[-_ ]?en[:\s]*", "ru", "en"),
    (r"^en[-_ ]?ru[:\s]*", "en", "ru"),
]

def get_direction(text):
    text = text.strip()
    for pattern, src, dst in PATTERNS:
        if re.match(pattern, text, re.IGNORECASE):
            clean = re.sub(pattern, "", text, count=1, flags=re.IGNORECASE).strip()
            return clean, src, dst
    try:
        language = detect(text)
    except LangDetectException:
        language = "ru"
    if language == "ru":
        return text, "ru", "en"
    return text, language, "ru"

def translate(text, source, target):
    try:
        return GoogleTranslator(source=source, target=target).translate(text)
    except Exception as error:
        logging.error(f"Ошибка перевода {source}->{target}: {error}")
        return None

@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "🌐 Привет! Я бот-переводчик.\n\n"
        "Просто отправь мне текст, и я его переведу.\n\n"
        "Примеры:\n"
        "Hello, how are you?\n"
        "Привет, как дела?\n\n"
        "Можно указать направление:\n"
        "ru-en: Привет, мир!\n"
        "en-ru: Hello, world!"
    )

@dp.message(F.text)
async def message_translate(message: Message):
    text = message.text.strip()
    if not text:
        return
    clean_text, source, target = get_direction(text)
    if not clean_text:
        await message.answer("❌ Напиши текст для перевода.")
        return
    translated = await asyncio.to_thread(translate, clean_text, source, target)
    if not translated:
        await message.answer("❌ Не удалось выполнить перевод. Попробуй ещё раз.")
        return
    if len(translated) > 4000:
        translated = translated[:4000] + "..."
    await message.answer(translated)

@dp.inline_query()
async def inline_translate(query: InlineQuery):
    text = query.query.strip()
    if not text:
        result = InlineQueryResultArticle(
            id="help",
            title="🌐 Переводчик",
            description="Напиши текст после имени бота",
            input_message_content=InputTextMessageContent(
                message_text="🌐 Переводчик\n\nПримеры:\n@имя_бота привет\n@имя_бота hello"
            )
        )
        await query.answer(results=[result], cache_time=0, is_personal=True)
        return

    clean_text, source, target = get_direction(text)
    translated = await asyncio.to_thread(translate, clean_text, source, target)

    if not translated:
        result = InlineQueryResultArticle(
            id="error",
            title="❌ Ошибка перевода",
            description="Попробуй ещё раз",
            input_message_content=InputTextMessageContent(
                message_text="❌ Не удалось выполнить перевод."
            )
        )
        await query.answer(results=[result], cache_time=0, is_personal=True)
        return

    title = translated[:97] + "..." if len(translated) > 100 else translated
    result = InlineQueryResultArticle(
        id="translation",
        title=title,
        description="Нажми, чтобы отправить перевод",
        input_message_content=InputTextMessageContent(message_text=translated)
    )
    await query.answer(results=[result], cache_time=0, is_personal=True)

async def main():
    logging.info("🚀 Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
