# 🎁 Telegram Gift Userbot

Telethon yordamida o'z Telegram akkauntingizdan **Star Gift** (yulduzli sovg'a)
yuborish uchun oddiy userbot.

> ⚠️ **Ogohlantirish:** Bu userbot — ya'ni sizning shaxsiy akkauntingiz nomidan
> ishlaydi. Telegram qoidalariga rioya qiling. Sessiya fayli (`*.session`) va
> `.env` — akkauntingiz kalitlari, ularni hech kimga bermang va git'ga
> joylamang (`.gitignore` allaqachon himoyalaydi).

## O'rnatish

```bash
# 1. Virtual muhit (allaqachon yaratilgan bo'lsa, o'tkazib yuboring)
python3 -m venv .venv
source .venv/bin/activate

# 2. Paketlar
pip install -r requirements.txt

# 3. Sozlama
cp .env.example .env
```

`.env` faylini to'ldiring — `API_ID` va `API_HASH` ni
[my.telegram.org](https://my.telegram.org) > *API development tools* dan oling:

```env
API_ID=1234567
API_HASH=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
SESSION_NAME=userbot_session
```

## Ishga tushirish

```bash
source .venv/bin/activate
python "userbot gift.py"
```

Birinchi marta ishga tushganda Telegram telefon raqami va kodni so'raydi.
Keyin sessiya `userbot_session.session` faylida saqlanadi.

> **VS Code:** pastdagi panelda Python interpreter sifatida `.venv` ni tanlang
> (`Cmd+Shift+P` → *Python: Select Interpreter* → `.venv`), shunda import
> ogohlantirishlari yo'qoladi.

## Buyruqlar

Buyruqlarni **o'zingizning** istalgan chatingizga yozasiz (userbot faqat
sizning xabarlaringizga javob beradi):

| Buyruq | Vazifasi |
|--------|----------|
| `.help` | Buyruqlar ro'yxati |
| `.gifts` | Mavjud giftlar va ularning ID lari |
| `.addgift <ID>` | Ro'yxatga yangi gift ID qo'shish |
| `.delgift <ID>` | Ro'yxatdan gift ID ni olib tashlash |
| `.preview <ID>` | Gift stikerini ko'rish |
| `.balance` | Stars balansi |
| `.send` | Gift yuborish jarayonini boshlaydi |
| `.cancel` | Joriy jarayonni bekor qiladi |
| `.me` | Profil ma'lumotlari |
| `.state` | Joriy holatni ko'rsatadi |

### Gift yuborish jarayoni

1. `.send` — boshlash
2. **Gift ID** — raqam (`.gifts` orqali ko'rish mumkin)
3. **Kimga** — `@username` yoki raqamli ID
4. **Xabar** — gift bilan matn yoki `.skip`
5. **Maxfiylik** — `.anon` (yashirin) yoki `.public` (ochiq)

## AWS ga joylash

Serverga (AWS EC2 + Docker) joylash bo'yicha to'liq qadamlar — [DEPLOY.md](DEPLOY.md).
Qisqacha:

1. Lokalda `python gen_session.py` ishlatib `STRING_SESSION` oling.
2. EC2 (t4g.nano) yarating, Docker o'rnating.
3. Loyihani yuboring, serverda `.env` (API_ID, API_HASH, STRING_SESSION) yarating.
4. `docker compose up -d --build`.

## Loyiha tuzilishi

```
gift_sender/
├── userbot gift.py      # Asosiy kod (bot)
├── gen_session.py       # StringSession generator (lokalda 1 marta)
├── requirements.txt     # Bog'liqliklar
├── Dockerfile           # Konteyner ta'rifi
├── docker-compose.yml   # Ishga tushirish (auto-restart)
├── .dockerignore
├── .env.example         # Sozlama namunasi
├── .env                 # Maxfiy sozlamalar (git'da yo'q)
├── .gitignore
├── DEPLOY.md            # AWS EC2 yo'riqnomasi
└── README.md
```
