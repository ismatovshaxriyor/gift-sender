# 🚀 AWS EC2 ga joylash (Docker)

Bu userbot **doimiy ishlaydigan** jarayon, shuning uchun kichik **EC2** instance
unga eng mos. Quyida to'liq qadamlar.

> Hisob: `305121990923` · Region misol: `eu-north-1` (o'zingiznikiga moslang)

---

## 0. Sessiyani LOKALDA tayyorlang (eng muhim qadam)

Serverda telefon+kod kiritib bo'lmaydi, shuning uchun sessiyani avval o'z
kompyuteringizda yarating:

```bash
source .venv/bin/activate
cp .env.example .env          # API_ID va API_HASH ni to'ldiring
python gen_session.py         # telefon raqami + kodni kiriting
```

Skript `STRING_SESSION=1ApWap...` satrini chiqaradi. Uni nusxalang —
serverdagi `.env` ga shu kiritiladi.

---

## 1. EC2 instance yaratish

AWS Console → **EC2 → Launch instance**:

| Sozlama | Tavsiya |
|---------|---------|
| Name | `gift-userbot` |
| AMI | **Amazon Linux 2023** (ARM) |
| Instance type | **t4g.nano** (~$3/oy) yoki free-tier **t3.micro** |
| Key pair | yangi yarating (`.pem` faylni saqlang) |
| Network → Inbound | **faqat SSH (22)** o'z IP'ingizdan. Bot uchun kiruvchi port KERAK EMAS |
| Storage | 8 GB (default) yetarli |

Yoki CLI bilan (security group + key sizda bo'lsa):

```bash
aws ec2 run-instances \
  --image-id resolve:ssm:/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64 \
  --instance-type t4g.nano \
  --key-name SIZNING_KEY \
  --security-group-ids sg-xxxx \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=gift-userbot}]'
```

---

## 2. Serverga ulanish va Docker o'rnatish

**Ubuntu** (foydalanuvchi `ubuntu`):

```bash
ssh -i sizning-key.pem ubuntu@<EC2_PUBLIC_IP>

# Docker'ni rasmiy skript bilan (docker-ce + compose plugin)
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER && newgrp docker

# Tekshirish
docker --version && docker compose version
```

**Amazon Linux 2023** (foydalanuvchi `ec2-user`):

```bash
ssh -i sizning-key.pem ec2-user@<EC2_PUBLIC_IP>
sudo dnf install -y docker
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user && newgrp docker
# compose plugin
sudo dnf install -y docker-compose-plugin || (mkdir -p ~/.docker/cli-plugins && \
  curl -SL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)" \
  -o ~/.docker/cli-plugins/docker-compose && chmod +x ~/.docker/cli-plugins/docker-compose)
```

---

## 3. Loyihani serverga olish (GitHub orqali)

Serverda (EC2 ichida) reponi clone qiling — `.env` repoda yo'q, shuning uchun
sirlar yuklanmaydi:

```bash
# git odatda oldindan o'rnatilgan; bo'lmasa:
#   Ubuntu:        sudo apt install -y git
#   Amazon Linux:  sudo dnf install -y git
git clone https://github.com/ismatovshaxriyor/gift-sender.git
cd gift-sender
```

> Keyinchalik kodni yangilash uchun: server ichida `git pull` qiling, so'ng
> `docker compose up -d --build`.

**Muqobil (GitHub'siz):** lokal kompyuteringizdan to'g'ridan-to'g'ri yuborish —
```bash
rsync -av --exclude='.venv' --exclude='*.session*' --exclude='.env' \
  -e "ssh -i sizning-key.pem" \
  ./ ec2-user@<EC2_PUBLIC_IP>:~/gift-sender/
```

---

## 4. Serverda `.env` yaratish va ishga tushirish

```bash
cd ~/gift_sender
cat > .env <<'EOF'
API_ID=1234567
API_HASH=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
STRING_SESSION=1ApWap...   # gen_session.py chiqargan satr
EOF
chmod 600 .env

docker compose up -d --build      # qurish va fon rejimida ishga tushirish
docker compose logs -f            # loglarni ko'rish (Ctrl+C chiqish)
```

`✅ Userbot ishga tushdi — @username` ko'rinsa — tayyor. Telegram'da `.help` yozib sinab ko'ring.

---

## 5. Boshqaruv

```bash
docker compose ps          # holat
docker compose logs -f     # loglar
docker compose restart     # qayta ishga tushirish
docker compose down        # to'xtatish
docker compose up -d --build   # kod yangilangach qayta qurish
```

`restart: unless-stopped` (compose'da) tufayli bot **server qayta yuklansa
ham avtomatik ishga tushadi** (`docker` xizmati `enable` qilingani uchun).

---

## Maxfiylik bo'yicha eng yaxshi amaliyot (ixtiyoriy)

`.env` ni serverda ochiq saqlash o'rniga **AWS SSM Parameter Store**'da
SecureString sifatida saqlash mumkin:

```bash
# Lokalda — sirlarni saqlash
aws ssm put-parameter --name /gift-userbot/API_ID     --type String       --value "1234567"
aws ssm put-parameter --name /gift-userbot/API_HASH   --type SecureString  --value "xxxx"
aws ssm put-parameter --name /gift-userbot/STRING_SESSION --type SecureString --value "1ApWap..."
```

Serverda (instance'ga `AmazonSSMReadOnlyAccess` IAM role biriktirilgan bo'lsa):

```bash
cat > .env <<EOF
API_ID=$(aws ssm get-parameter --name /gift-userbot/API_ID --query Parameter.Value --output text)
API_HASH=$(aws ssm get-parameter --name /gift-userbot/API_HASH --with-decryption --query Parameter.Value --output text)
STRING_SESSION=$(aws ssm get-parameter --name /gift-userbot/STRING_SESSION --with-decryption --query Parameter.Value --output text)
EOF
chmod 600 .env
```

Bu sirlarni serverda ochiq matn sifatida saqlamaslik imkonini beradi.

---

## Xarajatni nazorat qilish

- **t4g.nano**: ~$3/oy. To'xtatib qo'ysangiz (stop) — faqat disk (~$0.8/oy) hisoblanadi.
- Free-tier (yangi akkaunt 12 oy): **t3.micro** 750 soat/oy bepul.
- Botni butunlay o'chirish: `docker compose down` + EC2 instance'ni **terminate**.
```
