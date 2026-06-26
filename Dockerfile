FROM python:3.12-slim

# Buferlanmagan loglar (docker logs uchun)
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Avval bog'liqliklar — kesh qatlamini saqlash uchun
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Ilova kodi (manba fayl ruxsati 600 bo'lishi mumkin — hammaga o'qiladigan qilamiz)
COPY --chmod=0644 ["userbot gift.py", "./userbot_gift.py"]

# Root bo'lmagan foydalanuvchi
RUN useradd --create-home appuser
USER appuser

CMD ["python", "userbot_gift.py"]
