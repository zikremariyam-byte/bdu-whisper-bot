
import os
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_USERNAME = "@BDUWHISPER"
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "💜 Welcome to BDU WHISPER!\n\n"
        "Share your thoughts, stories, and university experiences.\n\n"
        "Use /confess to submit a confession.\n\n"
        "Please don't share passwords, phone numbers, addresses, "
        "or private information. Avoid targeting or harassing others."
    )


async def confess(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["waiting_for_confession"] = True
    context.user_data.pop("pending_confession", None)

    keyboard = [[
        InlineKeyboardButton("❌ Cancel", callback_data="cancel_confession")
    ]]

    await update.message.reply_text(
        "💌 Write your confession below.\n\n"
        "You will review it before publishing.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def cancel_confession(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    context.user_data["waiting_for_confession"] = False
    context.user_data.pop("pending_confession", None)

    await query.edit_message_text(
        "❌ Confession cancelled.\n\n"
        "You can start again using /confess."
    )


async def receive_confession(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not context.user_data.get("waiting_for_confession"):
        return

    confession = update.message.text

    if not confession:
        await update.message.reply_text("Please send text.")
        return

    if len(confession) > 4000:
        await update.message.reply_text(
            "Your confession is too long. Keep it under 4000 characters."
        )
        return

    context.user_data["waiting_for_confession"] = False
    context.user_data["pending_confession"] = confession

    keyboard = [[
        InlineKeyboardButton("✅ Publish", callback_data="publish_confession"),
        InlineKeyboardButton("❌ Cancel", callback_data="discard_confession")
    ]]

    await update.message.reply_text(
        "💌 Your confession preview:\n\n"
        f"{confession}\n\n"
        "Do you want to publish it?",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def publish_confession(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    confession = context.user_data.get("pending_confession")

    if not confession:
        await query.edit_message_text(
            "This confession is no longer available. Use /confess again."
        )
        return

    try:
        await context.bot.send_message(
            chat_id=CHANNEL_USERNAME,
            text=f"💜 BDU WHISPER\n\n{confession}"
        )

        context.user_data.pop("pending_confession", None)

        await query.edit_message_text(
            "💜 Your confession has been published!"
        )

    except Exception as error:
        print("Publishing error:", error)
        await query.edit_message_text(
            "Sorry, publishing failed. Please try again later."
        )


async def discard_confession(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    context.user_data.pop("pending_confession", None)

    await query.edit_message_text(
        "❌ Your confession was not published.\n\n"
        "Use /confess to submit another one."
    )


async def delete_post(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_user.id != ADMIN_ID or ADMIN_ID == 0:
        await update.message.reply_text("⛔ You are not authorized.")
        return

    if not context.args:
        await update.message.reply_text(
            "Use this format:\n/delete POST_ID\n\n"
            "You can find POST_ID at the end of the channel post link."
        )
        return

    try:
        message_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Please enter a valid post ID.")
        return

    context.user_data["pending_delete"] = message_id

    keyboard = [[
        InlineKeyboardButton("🗑 Confirm Delete", callback_data="confirm_delete"),
        InlineKeyboardButton("❌ Cancel", callback_data="cancel_delete")
    ]]

    await update.message.reply_text(
        f"Are you sure you want to delete channel post {message_id}?",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def confirm_delete(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID or ADMIN_ID == 0:
        await query.edit_message_text("⛔ You are not authorized.")
        return

    message_id = context.user_data.pop("pending_delete", None)

    if message_id is None:
        await query.edit_message_text("No pending deletion was found.")
        return

    try:
        await context.bot.delete_message(
            chat_id=CHANNEL_USERNAME,
            message_id=message_id
        )

        await query.edit_message_text("✅ Channel post deleted.")

    except Exception as error:
        print("Deletion error:", error)
        await query.edit_message_text(
            "Could not delete this post. Check its ID and bot permissions."
        )


async def cancel_delete(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID or ADMIN_ID == 0:
        await query.edit_message_text("⛔ You are not authorized.")
        return

    context.user_data.pop("pending_delete", None)

    await query.edit_message_text("❌ Deletion cancelled.")


def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN is missing from your .env file!")

    if ADMIN_ID == 0:
        raise ValueError("ADMIN_ID is missing from your .env file!")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("confess", confess))
    app.add_handler(CommandHandler("delete", delete_post))

    app.add_handler(
        CallbackQueryHandler(cancel_confession, pattern="^cancel_confession$")
    )
    app.add_handler(
        CallbackQueryHandler(publish_confession, pattern="^publish_confession$")
    )
    app.add_handler(
        CallbackQueryHandler(discard_confession, pattern="^discard_confession$")
    )
    app.add_handler(
        CallbackQueryHandler(confirm_delete, pattern="^confirm_delete$")
    )
    app.add_handler(
        CallbackQueryHandler(cancel_delete, pattern="^cancel_delete$")
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            receive_confession
        )
    )

    print("BDU WHISPER is running!")
    app.run_polling()


if __name__ == "__main__":
    main()
