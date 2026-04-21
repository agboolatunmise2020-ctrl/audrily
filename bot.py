import os
import io
from flask import Flask
from threading import Thread
import img2pdf
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

# Flask setup for Render Health Check
app = Flask('')

@app.route('/')
def home():
    return "Audrily is live!"

def run_flask():
    app.run(host='0.0.0.0', port=8080)

TOKEN = os.environ.get("BOT_TOKEN")

# Main menu buttons
def main_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("📖 How to Use", callback_data='how_to_use')],
        [InlineKeyboardButton("🛡️ Privacy Policy", callback_data='privacy')],
        [InlineKeyboardButton("❓ Help / Support", callback_data='help')]
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to Audrily! I convert your images into high-quality PDFs.",
        reply_markup=main_menu_keyboard()
    )

async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if 'images' not in context.user_data:
        context.user_data['images'] = []
    
    file = await update.message.photo[-1].get_file()
    img_byte_array = await file.download_as_bytearray()
    context.user_data['images'].append(io.BytesIO(img_byte_array))

    # Button to trigger conversion
    keyboard = [[InlineKeyboardButton("✅ Convert to PDF", callback_data='convert')]]
    await update.message.reply_text(
        f"Image {len(context.user_data['images'])} received! Send more or tap below.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_non_image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Corrects users if they send the wrong thing."""
    keyboard = [[InlineKeyboardButton("📖 View Instructions", callback_data='how_to_use')]]
    await update.message.reply_text(
        "⚠️ That's not an image. Please send photos as 'Gallery/Photo' items so I can convert them.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == 'how_to_use':
        await query.edit_message_text(
            "📝 **How to use Audrily:**\n\n1. Send one or more photos to the bot.\n2. Tap the 'Convert' button.\n3. Receive your PDF instantly!",
            reply_markup=main_menu_keyboard()
        )
    
    elif query.data == 'privacy':
        await query.edit_message_text(
            "🔒 **Privacy:** We don't store your files. Images are processed in real-time and deleted immediately after conversion.",
            reply_markup=main_menu_keyboard()
        )

    elif query.data == 'help':
        await query.edit_message_text(
            "❓ **Need help?** Make sure you are sending images as 'Photos' and not as 'Files' for the fastest conversion.",
            reply_markup=main_menu_keyboard()
        )

    elif query.data == 'convert':
        images = context.user_data.get('images', [])
        if not images:
            await query.edit_message_text("No images found. Send some photos first!")
            return

        await query.edit_message_text("🔄 Processing your PDF... please wait.")
        
        try:
            pdf_bytes = img2pdf.convert([img.getvalue() for img in images])
            await context.bot.send_document(
                chat_id=update.effective_chat.id,
                document=io.BytesIO(pdf_bytes),
                filename="Audrily_Document.pdf",
                caption="✅ **Task Completed!** Your PDF is ready."
            )
            context.user_data['images'] = [] # Clear memory
        except Exception as e:
            await query.edit_message_text("❌ An error occurred during conversion. Please try again.")

if __name__ == '__main__':
    Thread(target=run_flask).start()

    app_bot = ApplicationBuilder().token(TOKEN).build()
    
    # Handlers
    app_bot.add_handler(CommandHandler("start", start))
    app_bot.add_handler(MessageHandler(filters.PHOTO, handle_image))
    # Corrects people who send text/other files
    app_bot.add_handler(MessageHandler(filters.ALL & ~filters.PHOTO & ~filters.COMMAND, handle_non_image))
    app_bot.add_handler(CallbackQueryHandler(button_handler))

    app_bot.run_polling()
