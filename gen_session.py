"""
StringSession generator — LOKALDA bir marta ishlatiladi.

Bu skript Telegram'ga interaktiv kiradi (telefon raqami + kod) va natijada
bitta uzun `STRING_SESSION` satrini chiqaradi. Shu satrni serverdagi `.env`
fayliga (yoki AWS SSM Parameter Store'ga) joylang — shunda serverda qayta
login qilish shart bo'lmaydi.

Ishlatish:
    python gen_session.py
"""

import asyncio
import os

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession

load_dotenv()

API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")

if not API_ID or not API_HASH:
    raise SystemExit("❌ Avval .env faylida API_ID va API_HASH ni to'ldiring.")


async def main():
    print("📱 Telegram'ga kirish... (telefon raqami va kodni kiriting)\n")

    async with TelegramClient(StringSession(), API_ID, API_HASH) as client:
        me = await client.get_me()
        session_string = client.session.save()

    print(f"\n✅ Kirildi: @{me.username} ({me.id})\n")
    print("=" * 60)
    print("Quyidagi satrni .env fayliga STRING_SESSION sifatida qo'ying:")
    print("=" * 60)
    print(f"\nSTRING_SESSION={session_string}\n")
    print("⚠️  Bu satr akkauntingiz kalitiga teng — hech kimga bermang!")


if __name__ == "__main__":
    asyncio.run(main())
