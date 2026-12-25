
# =======================================================
# 📩 JOIN REQUEST → PRIVATE WELCOME
# Original code ©️ kirti Bots (kirtibots), MIT License
# =======================================================

import html
import random

from pyrogram import filters
from pyrogram.types import (
    CallbackQuery,
    ChatJoinRequest,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from pyrogram.enums import ButtonStyle

import config
from VIVAANXMUSIC import app
from VIVAANXMUSIC.utils.database import get_assistant, get_lang
from strings import get_string


@app.on_chat_join_request(group=10)
async def join_request_welcome(client, request: ChatJoinRequest):

    user = request.from_user

    if not user:
        return

    try:
        assistant = await get_assistant(request.chat.id)

        if assistant and user.id == assistant.id:
            return

        language = await get_lang(request.chat.id)
        _ = get_string(language)

        user_chat_id = (
            getattr(request, "user_chat_id", None) or user.id
        )

        group_title = html.escape(
            request.chat.title or "ᴛʜɪs ɢʀᴏᴜᴘ"
        )

        caption = (
            f"<b>❏ ˹ᴡєʟᴄᴏϻє, {user.mention} 🇮🇳˼</b>\n\n"
            f"˹ʏᴏᴜʀ ʀєǫᴜєsᴛ ᴛᴏ ᴊᴏɪη "
            f"<b>{group_title}</b> ʜᴧs ʙєєη ʀєᴄєɪᴠᴇᴅ˼ ✅\n\n"
            f"˹єηᴊσʏ ᴜηʟɪϻɪᴛєᴅ ϻᴜsɪᴄ ᴧηᴅ ᴠɪʙєs˼ 🎧\n\n"
            f"❏ ʜɪɢʜ ǫᴜᴧʟɪᴛʏ ϻᴜsɪᴄ 🎶\n"
            f"❏ ғᴧsᴛ & sϻᴏᴏᴛʜ ᴘʟᴧʏʙᴧᴄᴋ ♡\n"
            f"❏ sᴛᴧʙʟє ϻᴜsɪᴄ єxᴘєʀɪєηᴄє ✨\n\n"
            f"˹ᴜsє /start ᴛᴏ ʙєɢɪη˼"
        )

        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        "ᴍσʀє ɪηғσ",
                        callback_data="abot_cb",
                        style=ButtonStyle.PRIMARY,
                    )
                ],
                [
                    InlineKeyboardButton(
                        "ᴜᴘᴅᴧᴛєs",
                        url=config.SUPPORT_CHANNEL,
                        style=ButtonStyle.SUCCESS,
                    ),
                    InlineKeyboardButton(
                        "sᴜᴘᴘσʀᴛ",
                        url=config.SUPPORT_CHAT,
                        style=ButtonStyle.DANGER,
                    ),
                ],
            ]
        )

        await app.send_photo(
            chat_id=user_chat_id,
            photo=random.choice(config.START_VIDS),
            has_spoiler=True,
            caption=caption,
            reply_markup=keyboard,
        )

    except Exception as ex:
        print(
            f"[JOIN REQUEST] {type(ex).__name__}: {ex}"
        )


@app.on_callback_query(
    filters.regex(r"^abot_cb$") & ~config.BANNED_USERS
)
async def join_request_more_info(client, query: CallbackQuery):

    await query.answer(
        "🎧 Music bot for Telegram voice chats.\n\n"
        "Add me to your group, make me admin, "
        "then use /play with a song name.\n\n"
        "Send /start for all commands.",
        show_alert=True,
    )
    
