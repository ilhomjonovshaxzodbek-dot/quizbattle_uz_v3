FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY questions_full_735.json dictionary.json ./
RUN useradd -m appuser
USER appuser
EXPOSE 8000
# Har ishga tushganda jadvallar va standart tariflar yaratiladi (xavfsiz, takrorlansa ham bo'ladi).
# SEED_ON_START=true bo'lsa savollar ham yuklanadi (takroriy yuklanmaydi).
CMD ["sh", "-c", "python -m app.init_db $( [ \"$SEED_ON_START\" = true ] && echo --seed ) && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
