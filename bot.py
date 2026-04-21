import os
import io
from flask import Flask
from threading import Thread
import img2pdf
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# Flask setup for Render Health Check
app = Flask('')

@app.route('/')
def home():
    return "Bot is running!"

def run_flask():
    app.run(host='0.0.0.0', port=8080)

# Bot Logic
TOKEN = os.environ.get("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # 4 Buttons to comply with ad destination policies/navigation
    keyboard = [
        [InlineKeyboardButton("Help & Usage", callback_data='help')],
        [InlineKeyboardButton("Privacy Policy", callback_data='privacy')],
        [InlineKeyboardButton("Our Channel", url='https://t.me/your_channel')],
        [InlineKeyboardButton("Contact Support", url='https://t.me/your_handle')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "Welcome to Audrily! Send me one or more images, and I will convert them to a PDF.",
        reply_markup=reply_markup
    )

async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Store images in user_data to allow multiple images
    if 'images' not in context.user_data:
        context.user_data['images'] = []
    
    file = await update.message.photo[-1].get_file()
    img_byte_array = await file.download_as_bytearray()
    context.user_data['images'].append(io.BytesIO(img_byte_array))

    # Single button to trigger conversion
    keyboard = [[InlineKeyboardButton("Convert to PDF Now", callback_data='convert')]]
    await update.message.reply_text(
        f"Image {len(context.user_data['images'])} received. Send more or click below.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def convert_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    images = context.user_data.get('images', [])
    if not images:
        await query.edit_message_text("No images found. Please send photos first.")
        return

    await query.edit_message_text("Converting... please wait.")
    
    pdf_bytes = img2pdf.convert([img.getvalue() for img in images])
    
    await context.bot.send_document(
        chat_id=update.effective_chat.id,
        document=io.BytesIO(pdf_bytes),
        filename="Audrily_Export.pdf"
    )
    context.user_data['images'] = [] # Reset

if __name__ == '__main__':
    # Start Flask in a separate thread
    Thread(target=run_flask).start()

    # Start Telegram Bot
    app_bot = ApplicationBuilder().token(TOKEN).build()
    
    app_bot.add_handler(CommandHandler("start", start))
    app_bot.add_handler(MessageHandler(filters.PHOTO, handle_image))
    from telegram.ext import CallbackQueryHandler
    app_bot.add_handler(CallbackQueryHandler(convert_callback, pattern='convert'))

    app_bot.run_polling()
