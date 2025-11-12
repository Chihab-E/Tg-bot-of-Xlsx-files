import pandas as pd
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import io
import os
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

user_data = {}

# 🚀 /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_data.pop(user_id, None)  

    await update.message.reply_text(
        "👋 *مرحبا بيك!*\n\n"
        "📤 ابعثلي ملف Excel (.xlsx) فيه الأعمدة:\n"
        "`name`, `latitude`, `longitude`\n\n"
        "📍 من بعد ابعثلي اسم أي بلاصة باش نرجعلك موقعها على الخريطة!",
        parse_mode="Markdown"
    )

async def handle_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await update.message.reply_text("⏳ جاري معالجة الملف...")

    try:
        file = await update.message.document.get_file()
        file_bytes = await file.download_as_bytearray()

        df = pd.read_excel(io.BytesIO(file_bytes))

        required = {"name", "latitude", "longitude"}
        if not required.issubset(df.columns):
            await update.message.reply_text(
                f"❌ الملف ناقص الأعمدة: `{', '.join(required - set(df.columns))}`",
                parse_mode="Markdown"
            )
            return

        user_data[user_id] = df
        await update.message.reply_text(
            f"✅ تم تحميل الملف بنجاح!\n"
            f"📊 عدد البلايص: *{len(df)}*\n\n"
            f"🔍 ابعث اسم بلاصة للبحث عنها.",
            parse_mode="Markdown"
        )

    except Exception as e:
        await update.message.reply_text(f"❌ خطأ أثناء قراءة الملف:\n`{str(e)}`", parse_mode="Markdown")

async def search_place(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    query = update.message.text.strip()

    if user_id not in user_data:
        await update.message.reply_text(
            "⚠️ لازم تبعث ملف Excel الأول!\nاكتب /start باش تبدا من جديد.",
            parse_mode="Markdown"
        )
        return

    df = user_data[user_id]
    result = df[df["name"].str.contains(query, case=False, na=False)]

    if result.empty:
        await update.message.reply_text("❌ ما لقيتش هذي البلاصة.")
        return

    count = len(result)
    if count > 10:
        result = result.head(10)
        await update.message.reply_text(f"🔍 لقيت {count} نتيجة، نوريك أول 10:")

    for _, row in result.iterrows():
        lat, lon = row["latitude"], row["longitude"]
        url = f"https://maps.google.com/?q={lat},{lon}"
        await update.message.reply_text(
            f"📍 *{row['name']}*\n[افتح في Google Maps]({url})",
            parse_mode="Markdown"
        )

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print(f"⚠️ Error: {context.error}")
    if update and update.message:
        await update.message.reply_text("❌ صار خطأ، جرب /start من جديد.")

def main():
    if not TOKEN:
        print("❌ التوكن مش موجود! تأكد من ملف .env")
        return
        
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Document.FileExtension("xlsx"), handle_file))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_place))
    app.add_error_handler(error_handler)

    print("🤖 Bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
