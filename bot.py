import os
import logging
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters
)
from handlers import (
    handle_start,
    handle_url,
    handle_image,
    handle_save_command
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

load_dotenv()


def main():
    token = os.getenv('BOT_TOKEN')
    app = ApplicationBuilder().token(token).build()

    # Commands
    app.add_handler(CommandHandler('start', handle_start))
    app.add_handler(CommandHandler('save', handle_save_command))

    # Messages
    app.add_handler(MessageHandler(filters.PHOTO, handle_image))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_url))

    print("Bot started...")
    app.run_polling()


if __name__ == '__main__':
    main()