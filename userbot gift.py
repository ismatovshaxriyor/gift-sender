"""
Telegram Userbot — Star Gift yuboruvchi.

Telethon yordamida o'z akkauntingizdan Telegram "Star Gift" (yulduzli sovg'a)
yuborish uchun oddiy buyruqlar to'plami.

Ishga tushirishdan oldin `.env` faylini to'ldiring (`.env.example` ga qarang).
"""

import asyncio
import logging
import os

from dotenv import load_dotenv
from telethon import TelegramClient, events
from telethon.errors import RPCError
from telethon.sessions import StringSession
from telethon.tl.functions.payments import (
    GetPaymentFormRequest,
    GetSavedStarGiftsRequest,
    GetStarGiftsRequest,
    GetStarsStatusRequest,
    SendStarsFormRequest,
)
from telethon.tl.types import Document, InputInvoiceStarGift, TextWithEntities

# --- Konfiguratsiya ----------------------------------------------------------

load_dotenv()

API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
SESSION_NAME = os.getenv("SESSION_NAME", "userbot_session")
# Serverda (headless) ishlatish uchun: `gen_session.py` orqali yaratilgan satr.
# Agar berilsa, fayl o'rniga shu sessiyadan foydalaniladi.
STRING_SESSION = os.getenv("STRING_SESSION", "")

# Faqat shu giftlar ko'rsatiladi va yuborishga ruxsat etiladi.
# Yangi gift qo'shish yoki olib tashlash uchun shu ro'yxatni tahrirlang.
ALLOWED_GIFT_IDS = [
    6026193266406327981,
    5969796561943660080,
    5935895822435615975,
    5893356958802511476,
    5866352046986232958,
    5800655655995968830,
    5801108895304779062,
    5956217000635139069,
    5922558454332916696,
    5974210632977745012,
]
ALLOWED_GIFT_SET = set(ALLOWED_GIFT_IDS)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("gift-userbot")

# Holatlar foydalanuvchi ID si bo'yicha saqlanadi.
user_states: dict[int, dict] = {}

# Katalogda yo'q giftlar narxini keshlash (qayta-qayta so'ramaslik uchun).
_price_cache: dict[int, int | None] = {}

if not API_ID or not API_HASH:
    raise SystemExit(
        "❌ API_ID va API_HASH topilmadi. `.env` faylini to'ldiring "
        "(namuna uchun `.env.example` ga qarang)."
    )

session = StringSession(STRING_SESSION) if STRING_SESSION else SESSION_NAME
client = TelegramClient(session, API_ID, API_HASH)


# --- Yordamchi funksiyalar ---------------------------------------------------

def parse_target(text: str):
    """Maqsadli foydalanuvchini username yoki raqamli ID sifatida qaytaradi."""
    text = text.strip()
    if text.lstrip("-").isdigit():
        return int(text)
    return text.lstrip("@") if text.startswith("@") else text


def gift_emoji(gift) -> str:
    """Gift stikeriga bog'langan emoji (topilmasa 🎁)."""
    sticker = getattr(gift, "sticker", None)
    for attr in getattr(sticker, "attributes", None) or []:
        alt = getattr(attr, "alt", None)
        if alt:
            return alt
    return "🎁"


async def find_gift_sticker(gift_id: int):
    """Gift stikerini (Document) qaytaradi: avval katalog, keyin kelgan giftlardan.

    Topilmasa None.
    """
    try:
        res = await client(GetStarGiftsRequest(hash=0))
        for g in res.gifts:
            if g.id == gift_id and isinstance(getattr(g, "sticker", None), Document):
                return g.sticker
    except Exception:  # noqa: BLE001
        pass

    try:
        saved = await client(GetSavedStarGiftsRequest(peer="me", offset="", limit=100))
        for sg in getattr(saved, "gifts", []):
            g = getattr(sg, "gift", None)
            if getattr(g, "id", None) == gift_id and isinstance(
                getattr(g, "sticker", None), Document
            ):
                return g.sticker
    except Exception:  # noqa: BLE001
        pass

    return None


class InsufficientStars(Exception):
    """Balansdagi yulduz gift narxidan kam bo'lganda."""

    def __init__(self, need: int, have: int):
        self.need, self.have = need, have
        super().__init__(f"Yetarli yulduz yo'q: kerak {need} ⭐, sizda {have} ⭐")


async def get_star_balance() -> int:
    """Joriy Stars balansi (butun son)."""
    me_peer = await client.get_input_entity("me")
    status = await client(GetStarsStatusRequest(peer=me_peer))
    return getattr(status.balance, "amount", status.balance)


async def do_send_gift(gift_id: int, target, hide_name: bool, message_text: str) -> int:
    """Bitta star gift yuboradi. Yulduz yetmasa InsufficientStars ko'taradi.

    Yuborilgan gift narxini (⭐) qaytaradi.
    """
    entity = await client.get_input_entity(target)
    invoice = InputInvoiceStarGift(
        entity,
        gift_id,
        hide_name=hide_name,
        message=TextWithEntities(message_text, []),
    )
    form = await client(GetPaymentFormRequest(invoice))
    price = sum(p.amount for p in form.invoice.prices)

    balance = await get_star_balance()
    if balance < price:
        raise InsufficientStars(price, balance)

    await client(SendStarsFormRequest(form.form_id, invoice))
    return price


async def fetch_gift_price(gift_id: int):
    """Katalogda yo'q gift narxi (⭐) — to'lov formasidan olinadi (keshlanadi).

    Forma muvaffaqiyatli olinsa, gift yuborilishi mumkin degani. Aks holda None.
    """
    if gift_id in _price_cache:
        return _price_cache[gift_id]
    try:
        me_peer = await client.get_input_entity("me")
        invoice = InputInvoiceStarGift(
            me_peer, gift_id, hide_name=False, message=TextWithEntities("", [])
        )
        form = await client(GetPaymentFormRequest(invoice))
        price = sum(p.amount for p in form.invoice.prices)
    except Exception:  # noqa: BLE001
        price = None
    _price_cache[gift_id] = price
    return price


# --- Buyruqlar ---------------------------------------------------------------

@client.on(events.NewMessage(pattern=r"^\.help$", outgoing=True))
async def help_command(event):
    await event.edit(
        "🤖 **Userbot buyruqlari:**\n\n"
        "🎁 `.send` — Gift yuborish\n"
        "📜 `.gifts` — Giftlar ro'yxati (ID lar)\n"
        "➕ `.addgift <ID>` — Yangi gift qo'shish\n"
        "➖ `.delgift <ID>` — Giftni olib tashlash\n"
        "👁 `.preview <ID>` — Gift stikerini ko'rish\n"
        "💰 `.balance` — Stars balansi\n"
        "❌ `.cancel` — Joriy jarayonni bekor qilish\n"
        "ℹ️ `.me` — Profil ma'lumotlari\n"
        "📋 `.state` — Joriy holat"
    )


@client.on(events.NewMessage(pattern=r"^\.addgift(?:\s+(\d+))?$", outgoing=True))
async def addgift_command(event):
    arg = event.pattern_match.group(1)
    if not arg:
        await event.edit("ℹ️ Foydalanish: `.addgift <gift_id>`")
        return

    gift_id = int(arg)
    if gift_id in ALLOWED_GIFT_SET:
        await event.edit(f"⚠️ Gift ID `{gift_id}` allaqachon ro'yxatda bor.")
        return

    ALLOWED_GIFT_IDS.append(gift_id)
    ALLOWED_GIFT_SET.add(gift_id)
    await event.edit(f"✅ Gift ID `{gift_id}` ruxsat etilganlar ro'yxatiga qo'shildi!")


@client.on(events.NewMessage(pattern=r"^\.delgift(?:\s+(\d+))?$", outgoing=True))
async def delgift_command(event):
    arg = event.pattern_match.group(1)
    if not arg:
        await event.edit("ℹ️ Foydalanish: `.delgift <gift_id>`")
        return

    gift_id = int(arg)
    if gift_id not in ALLOWED_GIFT_SET:
        await event.edit(f"⚠️ Gift ID `{gift_id}` ro'yxatda topilmadi.")
        return

    ALLOWED_GIFT_IDS.remove(gift_id)
    ALLOWED_GIFT_SET.discard(gift_id)
    await event.edit(f"🗑 Gift ID `{gift_id}` ro'yxatdan olib tashlandi.")



@client.on(events.NewMessage(pattern=r"^\.preview(?:\s+(\d+))?$", outgoing=True))
async def preview_command(event):
    arg = event.pattern_match.group(1)
    if not arg:
        await event.edit("ℹ️ Foydalanish: `.preview <gift_id>`")
        return

    gift_id = int(arg)
    await event.edit("⏳ Stiker qidirilmoqda...")
    sticker = await find_gift_sticker(gift_id)
    if sticker is None:
        await event.edit(
            "❌ Stiker topilmadi.\n"
            "__(Bu gift katalogda yo'q va sizga kelmagan bo'lishi mumkin.)__"
        )
        return

    await event.delete()
    await client.send_file(event.chat_id, sticker)


@client.on(events.NewMessage(pattern=r"^\.balance$", outgoing=True))
async def balance_command(event):
    await event.edit("⏳ Balans tekshirilmoqda...")
    try:
        bal = await get_star_balance()
    except RPCError as e:
        await event.edit(f"❌ Balansni olishda xato: {e}")
        return
    await event.edit(f"💰 Stars balansingiz: **{bal}** ⭐")


@client.on(events.NewMessage(pattern=r"^\.gifts$", outgoing=True))
async def gifts_command(event):
    """Ruxsat etilgan giftlarni ko'rsatadi (narx, emoji, yuborilishi)."""
    await event.edit("⏳ Giftlar tekshirilmoqda...")
    try:
        result = await client(GetStarGiftsRequest(hash=0))
    except RPCError as e:
        await event.edit(f"❌ Giftlarni olishda xato: {e}")
        return

    by_id = {g.id: g for g in getattr(result, "gifts", [])}
    lines = [f"🎁 **Giftlar** ({len(ALLOWED_GIFT_IDS)} ta):\n"]
    for gid in ALLOWED_GIFT_IDS:
        gift = by_id.get(gid)
        if gift is None:
            # Katalogda yo'q — yuborilishini va narxini formadan tekshiramiz.
            price = await fetch_gift_price(gid)
            if price is not None:
                lines.append(f"🎁 — ⭐️ {price} · `{gid}` ✅ yuborsa bo'ladi")
            else:
                lines.append(f"❓ `{gid}` — ❌ yuborib bo'lmaydi")
            continue

        emoji = gift_emoji(gift)
        stars = getattr(gift, "stars", "?")
        title = getattr(gift, "title", None)
        name = f" {title}" if title else ""

        tag = ""
        if getattr(gift, "sold_out", False):
            tag = " ❌ tugagan"
        elif getattr(gift, "limited", False):
            remains = getattr(gift, "availability_remains", None)
            total = getattr(gift, "availability_total", None)
            tag = f" 🔒 {remains}/{total}" if total else " 🔒 cheklangan"

        lines.append(f"{emoji}{name} — ⭐️ {stars} · `{gid}`{tag}")

    await event.edit("\n".join(lines))


@client.on(events.NewMessage(pattern=r"^\.send$", outgoing=True))
async def send_command(event):
    user_states[event.sender_id] = {"step": "gift_id"}
    await event.edit("🎁 Gift ID yuboring:\n__(`.gifts` orqali ID larni ko'rishingiz mumkin)__")


@client.on(events.NewMessage(pattern=r"^\.cancel$", outgoing=True))
async def cancel_command(event):
    if user_states.pop(event.sender_id, None) is not None:
        await event.edit("❌ Bekor qilindi!")
    else:
        await event.edit("⚠️ Bekor qiladigan jarayon yo'q!")


@client.on(events.NewMessage(pattern=r"^\.me$", outgoing=True))
async def me_command(event):
    me = await client.get_me()
    await event.edit(
        "👤 **Profil:**\n\n"
        f"🆔 ID: `{me.id}`\n"
        f"👤 Ism: {me.first_name}\n"
        f"📱 Username: @{me.username}"
    )


@client.on(events.NewMessage(pattern=r"^\.state$", outgoing=True))
async def state_command(event):
    state = user_states.get(event.sender_id)
    if state:
        await event.edit(f"📋 Holat: `{state}`")
    else:
        await event.edit("⚠️ Faol jarayon yo'q!")


COMMANDS = {
    ".help",
    ".send",
    ".gifts",
    ".addgift",
    ".delgift",
    ".preview",
    ".balance",
    ".cancel",
    ".me",
    ".state",
}


# Umumiy handler — jarayon (state) ichidagi javoblarni qabul qiladi.
@client.on(events.NewMessage(outgoing=True))
async def handle_message(event):
    text = event.raw_text.strip()
    cmd_name = text.split()[0] if text else ""
    # Faqat haqiqiy buyruqlarni o'tkazib yuboramiz; `.skip`/`.anon`/`.public` emas.
    if cmd_name in COMMANDS:
        return

    uid = event.sender_id
    state = user_states.get(uid)
    if state is None:
        return

    step = state["step"]

    if step == "gift_id":
        if not text.lstrip("-").isdigit():
            await event.reply("❌ Noto'g'ri Gift ID! Faqat raqam yuboring.")
            return
        gid = int(text)
        if gid not in ALLOWED_GIFT_SET:
            await event.reply(
                "❌ Bu gift ruxsat etilmagan.\n`.gifts` ro'yxatidan ID tanlang."
            )
            return
        state["gift_id"] = gid
        state["step"] = "target"
        await event.reply("👤 Kimga yuborilsin?\nUsername (`@user`) yoki ID yuboring:")

    elif step == "target":
        state["target"] = parse_target(text)
        state["step"] = "message"
        await event.reply("💬 Gift bilan xabar yozing yoki `.skip` yuboring:")

    elif step == "message":
        state["message"] = "" if text == ".skip" else text
        state["step"] = "anon"
        await event.reply("🔒 Yashirin yuborilsinmi? `.anon` (ha) yoki `.public` (yo'q):")

    elif step == "anon":
        choice = text.lower()
        if choice in (".anon", "anon"):
            hide_name = True
        elif choice in (".public", ".omaviy", "public"):
            hide_name = False
        else:
            await event.reply("❌ Iltimos `.anon` yoki `.public` yuboring!")
            return

        await event.reply("⏳ Yuborilmoqda...")
        try:
            price = await do_send_gift(
                state["gift_id"], state["target"], hide_name, state["message"]
            )
            await event.reply(f"✅ Gift yuborildi! ({price} ⭐ sarflandi)")
            log.info("Gift %s -> %s yuborildi", state["gift_id"], state["target"])
        except InsufficientStars as e:
            await event.reply(
                f"❌ {e}\n💰 Yulduz to'ldiring yoki arzonroq gift tanlang."
            )
            log.info("Yulduz yetmadi: %s", e)
        except RPCError as e:
            await event.reply(f"❌ Telegram xatosi: {e}")
            log.warning("Gift yuborishda RPC xato: %s", e)
        except Exception as e:  # noqa: BLE001 — foydalanuvchiga xabar berish uchun
            await event.reply(f"❌ Xato: {e}")
            log.exception("Gift yuborishda kutilmagan xato")
        finally:
            user_states.pop(uid, None)


# --- Ishga tushirish ---------------------------------------------------------

async def main():
    await client.start()
    me = await client.get_me()
    log.info("✅ Userbot ishga tushdi — @%s (%s)", me.username, me.id)
    log.info("Telegram'da `.help` yozib buyruqlarni ko'ring.")
    await client.run_until_disconnected()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("To'xtatildi.")
