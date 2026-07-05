"""
Telegram Beauty Group Spam Detector Bot
========================================
Monitors all group messages, classifies them with Gemini, and
restricts senders of spam (removes message, media, and invite permissions).

Usage:
    pip install -r requirements.txt
    python bot.py
"""
import logging
import sys
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from config import TELEGRAM_BOT_TOKEN, EXEMPT_ADMINS
from gemini_client import classify_message
from moderation import delete_and_restrict, is_admin

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("bot.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

# Silence noisy telegram internals
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.WARNING)


# ---------------------------------------------------------------------------
# Message handler
# ---------------------------------------------------------------------------
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Called for every text/caption message in a group.
    1. Skip if sender is a bot or admin.
    2. Extract the text content.
    3. Send to Gemini for classification.
    4. If spam → delete message + restrict user.
    """
    message = update.effective_message
    user = update.effective_user
    chat = update.effective_chat

    if not message or not user or not chat:
        return

    # Skip bots
    if user.is_bot:
        return

    # Skip admins (if configured)
    if EXEMPT_ADMINS and await is_admin(context.bot, chat.id, user.id):
        return

    # Extract text (regular message or media caption)
    text = message.text or message.caption
    if not text or not text.strip():
        # No textual content to analyse — skip silently
        return

    username = user.username or user.full_name or str(user.id)
    logger.info("Checking message from @%s in chat %d: %.80s…", username, chat.id, text)

    # Classify with Gemini
    result = await classify_message(text)
    is_spam: bool = result["is_spam"]
    reason: str = result["reason"]

    if is_spam:
        logger.warning(
            "SPAM detected from @%s (%d) | Reason: %s | Text: %.120s",
            username, user.id, reason, text,
        )
        await delete_and_restrict(
            bot=context.bot,
            chat_id=chat.id,
            user_id=user.id,
            message_id=message.message_id,
            username=username,
            reason=reason,
        )
    else:
        logger.debug("OK message from @%s: %s", username, reason)


# ---------------------------------------------------------------------------
# /status command (admin-only health check)
# ---------------------------------------------------------------------------
async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply with bot status info. Only works for group admins."""
    chat = update.effective_chat
    user = update.effective_user

    if not chat or not user:
        return

    if not await is_admin(context.bot, chat.id, user.id):
        return  # Silently ignore non-admins

    from config import GEMINI_MODEL
    await update.effective_message.reply_text(
        f"✅ *Beauty Guard Bot — Active*\n\n"
        f"• Model: `{GEMINI_MODEL}`\n"
        f"• Admin exemption: `{EXEMPT_ADMINS}`\n"
        f"• Chat: `{chat.title}` (`{chat.id}`)\n\n"
        f"Monitoring all messages. Spam → delete + restrict.",
        parse_mode="Markdown",
    )


# ---------------------------------------------------------------------------
# /unrestrict command — manually lift restrictions from a user
# ---------------------------------------------------------------------------
async def cmd_unrestrict(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Usage: Reply to a user's message with /unrestrict
    Restores full default chat permissions to the replied-to user.
    Admin-only.
    """
    chat = update.effective_chat
    user = update.effective_user
    message = update.effective_message

    if not chat or not user or not message:
        return

    if not await is_admin(context.bot, chat.id, user.id):
        return  # Silently ignore non-admins

    if not message.reply_to_message:
        await message.reply_text("⚠️ Reply to the user's message you want to unrestrict.")
        return

    target_user = message.reply_to_message.from_user
    if not target_user:
        await message.reply_text("Could not identify the target user.")
        return

    from telegram import ChatPermissions
    try:
        await context.bot.restrict_chat_member(
            chat_id=chat.id,
            user_id=target_user.id,
            permissions=ChatPermissions(
                can_send_messages=True,
                can_send_audios=True,
                can_send_documents=True,
                can_send_photos=True,
                can_send_videos=True,
                can_send_video_notes=True,
                can_send_voice_notes=True,
                can_send_polls=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
                can_invite_users=True,
            ),
        )
        target_name = target_user.username or target_user.full_name
        await message.reply_text(f"✅ Restored full permissions for @{target_name}.")
        logger.info(
            "Admin @%s unrestricted user @%s (%d) in chat %d",
            user.username, target_name, target_user.id, chat.id,
        )
    except Exception as e:
        await message.reply_text(f"❌ Failed to unrestrict: {e}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    logger.info("Starting Beauty Guard Bot…")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Only handle group/supergroup messages
    group_filter = filters.ChatType.GROUPS

    app.add_handler(MessageHandler(group_filter & (filters.TEXT | filters.CAPTION), handle_message))
    app.add_handler(CommandHandler("status", cmd_status, filters=group_filter))
    app.add_handler(CommandHandler("unrestrict", cmd_unrestrict, filters=group_filter))

    logger.info("Bot is polling. Press Ctrl+C to stop.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
