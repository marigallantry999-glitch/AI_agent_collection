import os
import asyncio
from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, BotCommand
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

from orchestrator import run_analysis
from orchestrator_dialog import run_dialog_analysis

load_dotenv()
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN не найден в .env")

# ---- Клавиатуры ----
def get_main_keyboard():
    return ReplyKeyboardMarkup([
        [KeyboardButton("📊 Анализ сайта")],
        [KeyboardButton("📄 Анализ диалога с DeepSeek")]
    ], resize_keyboard=True)

def get_done_keyboard():
    return ReplyKeyboardMarkup([[KeyboardButton("✅ Готово")]], resize_keyboard=True)

# ---- Хранилище сессий ----
user_sessions = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Я твой ИИ-агент для конкурентного анализа.\n\n"
        "Выбери режим работы:\n"
        "• '📊 Анализ сайта' – для сбора данных с сайта конкурента\n"
        "• '📄 Анализ диалога с DeepSeek' – для структурирования готового диалога\n\n"
        "⚠️ Сначала напиши название проекта/компании, которую анализируем.\n"
        "Например: 'Кофейня Ночной эспрессо'\n\n"
        "Затем загружай данные (ссылки, файлы, текст).\n"
        "Когда закончишь, нажми '✅ Готово'.\n\n"
        "📌 Я сгенерирую 6 отчётов: 3 в тёмной теме + 3 в светлой теме.",
        reply_markup=get_main_keyboard()
    )

async def handle_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id

    if text == "📊 Анализ сайта":
        user_sessions[user_id] = {"type": "site", "urls": [], "files": [], "texts": [], "project_name": None}
        await update.message.reply_text(
            "📥 Отправляй ссылки на сайты конкурентов, файлы или текст.\n"
            "• Ссылки (URL) – я соберу данные с сайта\n"
            "• Файлы (PDF, TXT) – извлеку текст\n"
            "• Текст – добавлю в общий анализ\n\n"
            "⚠️ Сначала напиши название проекта/компании, которую анализируем.\n"
            "Например: 'Кофейня Ночной эспрессо'\n\n"
            "Когда закончишь загрузку данных, нажми '✅ Готово'.\n\n"
            "📌 Я автоматически создам 6 отчётов: 3 тёмных + 3 светлых.",
            reply_markup=get_done_keyboard()
        )
        context.user_data['awaiting_project_name'] = True

    elif text == "📄 Анализ диалога с DeepSeek":
        user_sessions[user_id] = {"type": "dialog", "files": [], "project_name": None}
        await update.message.reply_text(
            "📥 Отправь файл с диалогом от DeepSeek (TXT, LOG, MD).\n"
            "Поддерживаются файлы любого размера – я разрежу их на смысловые блоки.\n\n"
            "⚠️ Сначала напиши название проекта/компании.\n"
            "Например: 'Анализ конкурентов'\n\n"
            "Когда загрузишь файл, нажми '✅ Готово'.\n\n"
            "📌 Я автоматически создам 6 отчётов: 3 тёмных + 3 светлых.",
            reply_markup=get_done_keyboard()
        )
        context.user_data['awaiting_project_name'] = True

    elif text == "✅ Готово":
        session = user_sessions.pop(user_id, None)
        if not session:
            await update.message.reply_text(
                "Сначала нажми '📊 Анализ сайта' или '📄 Анализ диалога с DeepSeek'.",
                reply_markup=get_main_keyboard()
            )
            return

        if not session.get("project_name"):
            await update.message.reply_text(
                "❌ Сначала укажи название проекта!\n"
                "Просто напиши его в чат.",
                reply_markup=get_main_keyboard()
            )
            return

        if session.get("type") == "site":
            await process_site_analysis(update, session)
        elif session.get("type") == "dialog":
            await process_dialog_analysis(update, session)

async def process_site_analysis(update: Update, session: dict):
    urls = session.get("urls", [])
    files = session.get("files", [])
    texts = session.get("texts", [])
    project_name = session.get("project_name")

    if not urls and not files and not texts:
        await update.message.reply_text("❌ Ты ничего не загрузил!")
        return

    await update.message.reply_text(
        f"🔍 Начинаю анализ сайта для проекта: **{project_name}**\n"
        f"• Ссылок: {len(urls)}\n"
        f"• Файлов: {len(files)}\n"
        f"• Текстов: {len(texts)}\n\n"
        "⏳ Это может занять 2-5 минут...\n"
        "📌 После завершения я пришлю 6 отчётов (3 тёмных + 3 светлых).",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

    try:
        # style больше не передаем!
        result = run_analysis(
            urls=urls,
            file_paths=files,
            extra_texts=texts,
            project_name=project_name
        )
        await send_reports(update, result)
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {str(e)}")
    finally:
        for f in files:
            if os.path.exists(f):
                try:
                    os.remove(f)
                except:
                    pass

async def process_dialog_analysis(update: Update, session: dict):
    files = session.get("files", [])
    project_name = session.get("project_name")

    if not files:
        await update.message.reply_text("❌ Ты не загрузил файл с диалогом!")
        return

    await update.message.reply_text(
        f"📄 Анализирую диалог с DeepSeek для проекта: **{project_name}**\n\n"
        "⏳ Это может занять несколько минут...\n"
        "📌 После завершения я пришлю 6 отчётов (3 тёмных + 3 светлых).",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

    try:
        # style больше не передаем!
        result = run_dialog_analysis(
            file_path=files[0],
            project_name=project_name
        )
        
        await send_reports(update, result)
        
        await update.message.reply_text(
            f"✅ Анализ завершён!\n"
            f"📊 Блоков: {len(result['blocks'])}\n"
            f"🔍 Фактов: {len(result['facts'])}\n"
            f"📂 Категорий: {len(result['grouped'].get('groups', {}))}\n"
            f"⚠️ Противоречий: {len(result['grouped'].get('contradictions', []))}"
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {str(e)}")
    finally:
        for f in files:
            if os.path.exists(f):
                try:
                    os.remove(f)
                except:
                    pass

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    if text in ["📊 Анализ сайта", "📄 Анализ диалога с DeepSeek", "✅ Готово"] or text.startswith("/"):
        return

    session = user_sessions.get(user_id)
    if not session:
        await update.message.reply_text(
            "Сначала нажми '📊 Анализ сайта' или '📄 Анализ диалога с DeepSeek'.",
            reply_markup=get_main_keyboard()
        )
        return

    # Если ожидаем название проекта
    if context.user_data.get('awaiting_project_name'):
        session["project_name"] = text
        context.user_data['awaiting_project_name'] = False
        await update.message.reply_text(
            f"✅ Название проекта сохранено: **{text}**\n\n"
            "Теперь загружай данные (ссылки, файлы, текст).\n"
            "Когда закончишь, нажми '✅ Готово'.",
            parse_mode="Markdown"
        )
        return

    if session.get("type") == "site":
        if text.startswith(("http://", "https://")):
            session["urls"].append(text)
            await update.message.reply_text(f"✅ Ссылка добавлена. Всего: {len(session['urls'])}")
        else:
            session["texts"].append(text)
            await update.message.reply_text(f"✅ Текст сохранён. Часть {len(session['texts'])}")
    else:
        await update.message.reply_text("Для диалогов загружай только файлы (TXT, LOG, MD).")

async def handle_documents(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    session = user_sessions.get(user_id)
    if not session:
        await update.message.reply_text(
            "Сначала нажми '📊 Анализ сайта' или '📄 Анализ диалога с DeepSeek'.",
            reply_markup=get_main_keyboard()
        )
        return

    document = update.message.document
    if not document:
        return

    file_name = document.file_name
    if not file_name:
        await update.message.reply_text("❌ Не удалось определить имя файла.")
        return

    # Проверка размера файла (максимум 20 MB)
    if document.file_size > 20 * 1024 * 1024:
        await update.message.reply_text("❌ Файл слишком большой! Максимум 20 MB.")
        return

    if session.get("type") == "dialog":
        if not file_name.lower().endswith(('.txt', '.log', '.md')):
            await update.message.reply_text("❌ Для диалогов поддерживаются только TXT, LOG, MD файлы.")
            return
        
        try:
            file = await context.bot.get_file(document.file_id)
            temp_dir = "temp_uploads"
            os.makedirs(temp_dir, exist_ok=True)
            file_path = os.path.join(temp_dir, f"{user_id}_dialog_{file_name}")
            await file.download_to_drive(file_path)
            session["files"].append(file_path)
            await update.message.reply_text(
                f"✅ Файл '{file_name}' загружен ({document.file_size // 1024} KB).\n"
                f"Нажми '✅ Готово' для начала анализа."
            )
        except Exception as e:
            await update.message.reply_text(f"❌ Не удалось загрузить файл: {str(e)}")

    elif session.get("type") == "site":
        supported = ['.pdf', '.txt', '.md', '.csv', '.json']
        if not any(file_name.lower().endswith(ext) for ext in supported):
            await update.message.reply_text(
                f"⚠️ Формат '{os.path.splitext(file_name)[1]}' не поддерживается.\n"
                f"Поддерживаются: {', '.join(supported)}"
            )
            return

        try:
            file = await context.bot.get_file(document.file_id)
            temp_dir = "temp_uploads"
            os.makedirs(temp_dir, exist_ok=True)
            file_path = os.path.join(temp_dir, f"{user_id}_{int(asyncio.get_event_loop().time())}_{file_name}")
            await file.download_to_drive(file_path)
            session["files"].append(file_path)
            await update.message.reply_text(
                f"✅ Файл '{file_name}' загружен.\n"
                f"Всего файлов: {len(session['files'])}"
            )
        except Exception as e:
            await update.message.reply_text(f"❌ Не удалось загрузить файл: {str(e)}")

async def send_reports(update: Update, result: dict):
    reports = result.get("reports", [])
    if not reports:
        await update.message.reply_text("⚠️ Отчёты не сгенерированы.")
        return

    # Отправляем все 6 файлов
    for file_path in reports:
        if os.path.exists(file_path):
            try:
                with open(file_path, "rb") as f:
                    await update.message.reply_document(
                        document=f,
                        filename=os.path.basename(file_path),
                        caption=f"📄 {os.path.basename(file_path)}"
                    )
            except Exception as e:
                await update.message.reply_text(f"❌ Ошибка при отправке {file_path}: {e}")

    await update.message.reply_text(
        "📊 **Анализ завершён!**\n\n"
        f"✅ Страниц проанализировано: {result.get('pages_analyzed', 'N/A')}\n"
        f"📄 Отправлено 6 отчётов:\n"
        f"   • 3 в тёмной теме 🌙\n"
        f"   • 3 в светлой теме ☀️\n\n"
        "Все отчёты отправлены выше.",
        parse_mode="Markdown"
    )

# ---------- ГЛАВНАЯ ФУНКЦИЯ ----------
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Regex("^(📊 Анализ сайта|📄 Анализ диалога с DeepSeek|✅ Готово)$"), handle_buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_documents))

    async def post_init(application):
        await application.bot.set_my_commands([
            BotCommand("start", "Запустить бота")
        ])

    app.post_init = post_init

    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    print("🤖 Бот запущен! Нажми /start для начала работы.")
    print("📊 Доступны два режима: анализ сайта и анализ диалога с DeepSeek")
    print("📌 Теперь бот ВСЕГДА генерирует 6 отчётов (3 тёмных + 3 светлых)")
    app.run_polling()

if __name__ == "__main__":
    main()