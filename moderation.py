"""
Moderation actions: delete message and restrict user permissions.
"""
import logging
from telegram import Bot, ChatPermissions
from telegram.error import TelegramError

logger = logging.getLogger(__name__)

# Permissions applied to a spammer:
# - Cannot send any messages or media
# - Cannot invite new members
# All other standard permissions remain unchanged (e.g. can read messages).
RESTRICTED_PERMISSIONS = ChatPermissions(
    can_send_messages=False,
    can_send_audios=False,
    can_send_documents=False,
    can_send_photos=False,
    can_send_videos=False,
    can_send_video_notes=False,
    can_send_voice_notes=False,
    can_send_polls=False,
    can_send_other_messages=False,
    can_add_web_page_previews=False,
    can_invite_users=False,
)


async def is_admin(bot: Bot, chat_id: int, user_id: int) -> bool:
    """Return True if user_id is an admin or owner of the chat."""
    try:
        member = await bot.get_chat_member(chat_id=chat_id, user_id=user_id)
        return member.status in ("administrator", "creator")
    except TelegramError as e:
        logger.warning("Could not check admin status for user %d: %s", user_id, e)
        return False  # Assume not admin — safer to check the message


async def delete_and_restrict(
    bot: Bot,
    chat_id: int,
    user_id: int,
    message_id: int,
    username: str,
    reason: str,
) -> None:
    """
    Delete the spam message and restrict the user so they can no longer
    send messages, media, or invite new members.
    The user remains visible in the group.
    """
    errors = []

    # 1. Delete the offending message
    try:
        await bot.delete_message(chat_id=chat_id, message_id=message_id)
        logger.info(
            "Deleted message %d from user %s (%d) in chat %d",
            message_id, username, user_id, chat_id,
        )
    except TelegramError as e:
        errors.append(f"delete: {e}")
        logger.error("Failed to delete message %d: %s", message_id, e)

    # 2. Restrict the user's permissions
    try:
        await bot.restrict_chat_member(
            chat_id=chat_id,
            user_id=user_id,
            permissions=RESTRICTED_PERMISSIONS,
        )
        logger.info(
            "Restricted user %s (%d) in chat %d | Reason: %s",
            username, user_id, chat_id, reason,
        )
    except TelegramError as e:
        errors.append(f"restrict: {e}")
        logger.error("Failed to restrict user %d: %s", user_id, e)

    if errors:
        logger.warning("Moderation completed with errors: %s", "; ".join(errors))
