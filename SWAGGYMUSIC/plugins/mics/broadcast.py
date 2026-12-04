import asyncio
import os

from pyrogram import filters
from pyrogram.enums import ChatMembersFilter
from pyrogram.errors import FloodWait

from SWAGGYMUSIC import app
from SWAGGYMUSIC.misc import SUDOERS
from SWAGGYMUSIC.utils.database import (
    get_active_chats,
    get_authuser_names,
    get_client,
    get_served_chats,
    get_served_users,
)
from SWAGGYMUSIC.utils.decorators.language import language
from SWAGGYMUSIC.utils.formatters import alpha_to_int
from config import adminlist

IS_BROADCASTING = False


async def _copy_broadcast_message(
    target_client,
    chat_id,
    source_chat_id,
    source_message,
    reply_markup=None,
    spoiler_file=None,
):
    """Copy a message while explicitly preserving Telegram media spoilers.

    Pyrogram 2.0.106's copy_message() does not expose has_spoiler. For
    spoiler media, re-upload the downloaded source with has_spoiler=True;
    for every other message keep the normal server-side copy behaviour.
    """
    has_spoiler = bool(getattr(source_message, "has_media_spoiler", False))

    if not has_spoiler or not spoiler_file:
        return await target_client.copy_message(
            chat_id=chat_id,
            from_chat_id=source_chat_id,
            message_id=source_message.id,
            reply_markup=reply_markup,
        )

    common = {
        "chat_id": chat_id,
        "caption": source_message.caption or "",
        "caption_entities": source_message.caption_entities,
        "has_spoiler": True,
        "reply_markup": reply_markup,
    }

    if source_message.photo:
        return await target_client.send_photo(
            photo=spoiler_file,
            **common,
        )

    if source_message.video:
        video = source_message.video
        return await target_client.send_video(
            video=spoiler_file,
            duration=video.duration,
            width=video.width,
            height=video.height,
            supports_streaming=getattr(video, "supports_streaming", True),
            **common,
        )

    if source_message.animation:
        animation = source_message.animation
        return await target_client.send_animation(
            animation=spoiler_file,
            duration=animation.duration,
            width=animation.width,
            height=animation.height,
            **common,
        )

    # Safety fallback for an unrecognised media type.
    return await target_client.copy_message(
        chat_id=chat_id,
        from_chat_id=source_chat_id,
        message_id=source_message.id,
        reply_markup=reply_markup,
    )


@app.on_message(filters.command("broadcast") & SUDOERS)
@language
async def braodcast_message(client, message, _):
    global IS_BROADCASTING

    if IS_BROADCASTING:
        return await message.reply_text("Already broadcasting in progress...")

    reply_markup = None

    # If reply message
    if message.reply_to_message:
        x = message.reply_to_message.id
        y = message.chat.id
        reply_markup = message.reply_to_message.reply_markup
    else:
        if len(message.command) < 2:
            return await message.reply_text(_["broad_2"])

        query = message.text.split(None, 1)[1]

        # Clean flags
        flags = ["-pin", "-nobot", "-pinloud", "-assistant", "-user"]
        for f in flags:
            query = query.replace(f, "")

        query = query.strip()

        if query == "":
            return await message.reply_text(_["broad_8"])

    IS_BROADCASTING = True
    spoiler_file = None
    source_message = None

    try:
        await message.reply_text(_["broad_1"])

        if message.reply_to_message:
            source_message = await app.get_messages(y, x)
            if getattr(source_message, "has_media_spoiler", False):
                spoiler_file = await app.download_media(source_message)
                if not spoiler_file:
                    await message.reply_text(
                        "Could not download the spoiler media; broadcast was stopped to avoid removing its spoiler."
                    )
                    return

        # ================= CHAT BROADCAST =================
        if "-nobot" not in message.text:
            sent = 0
            pin = 0

            chats = [
                int(chat["chat_id"])
                for chat in await get_served_chats()
            ]

            for i in chats:
                try:
                    if message.reply_to_message:
                        # COPY instead of FORWARD:
                        # no forwarded-from tag and reply markup is preserved.
                        m = await _copy_broadcast_message(
                            app, i, y, source_message, reply_markup, spoiler_file
                        )
                    else:
                        m = await app.send_message(i, text=query)

                    # Pin logic
                    if "-pin" in message.text:
                        try:
                            await m.pin(disable_notification=True)
                            pin += 1
                        except Exception as e:
                            print(f"Broadcast pin error in {i}: {e}")

                    elif "-pinloud" in message.text:
                        try:
                            await m.pin(disable_notification=False)
                            pin += 1
                        except Exception as e:
                            print(f"Broadcast pinloud error in {i}: {e}")

                    sent += 1
                    await asyncio.sleep(0.2)

                except FloodWait as fw:
                    await asyncio.sleep(fw.value)
                except Exception as e:
                    # Do not silently hide broadcast failures.
                    print(f"Chat broadcast error in {i}: {e}")
                    continue

            await message.reply_text(_["broad_3"].format(sent, pin))

        # ================= USER BROADCAST =================
        if "-user" in message.text:
            susr = 0

            users = [
                int(user["user_id"])
                for user in await get_served_users()
            ]

            for i in users:
                try:
                    if message.reply_to_message:
                        # COPY instead of FORWARD to avoid forwarded attribution.
                        await _copy_broadcast_message(
                            app, i, y, source_message, reply_markup, spoiler_file
                        )
                    else:
                        await app.send_message(i, text=query)

                    susr += 1
                    await asyncio.sleep(0.2)

                except FloodWait as fw:
                    await asyncio.sleep(fw.value)
                except Exception as e:
                    print(f"User broadcast error in {i}: {e}")
                    continue

            await message.reply_text(_["broad_4"].format(susr))

        # ================= ASSISTANT BROADCAST =================
        if "-assistant" in message.text:
            aw = await message.reply_text(_["broad_5"])
            text = _["broad_6"]

            # Correct package name for this repository.
            from SWAGGYMUSIC.core.userbot import assistants

            for num in assistants:
                sent = 0
                assistant_client = await get_client(num)

                async for dialog in assistant_client.get_dialogs():
                    try:
                        if message.reply_to_message:
                            await _copy_broadcast_message(
                                assistant_client,
                                dialog.chat.id,
                                y,
                                source_message,
                                reply_markup,
                                spoiler_file,
                            )
                        else:
                            await assistant_client.send_message(
                                dialog.chat.id,
                                text=query,
                            )

                        sent += 1
                        await asyncio.sleep(2)

                    except FloodWait as fw:
                        await asyncio.sleep(fw.value)
                    except Exception as e:
                        print(
                            f"Assistant broadcast error "
                            f"({num}) in {dialog.chat.id}: {e}"
                        )
                        continue

                text += _["broad_7"].format(num, sent)

            await aw.edit_text(text)

    finally:
        if spoiler_file and os.path.isfile(spoiler_file):
            try:
                os.remove(spoiler_file)
            except OSError as e:
                print(f"Broadcast spoiler temp-file cleanup error: {e}")

        # Always release the broadcast lock, even if an unexpected
        # exception occurs during the broadcast.
        IS_BROADCASTING = False


# ================= AUTO CLEAN =================
async def auto_clean():
    while True:
        await asyncio.sleep(10)
        try:
            served_chats = await get_active_chats()

            for chat_id in served_chats:
                if chat_id not in adminlist:
                    adminlist[chat_id] = []

                    async for user in app.get_chat_members(
                        chat_id, filter=ChatMembersFilter.ADMINISTRATORS
                    ):
                        if user.privileges.can_manage_video_chats:
                            adminlist[chat_id].append(user.user.id)

                    authusers = await get_authuser_names(chat_id)

                    for user in authusers:
                        user_id = await alpha_to_int(user)
                        adminlist[chat_id].append(user_id)

        except Exception as e:
            print(f"Broadcast auto_clean error: {e}")
            continue


asyncio.create_task(auto_clean())
