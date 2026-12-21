FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY backend/requirements.txt /tmp/backend-req.txt
COPY bot/requirements.txt /tmp/bot-req.txt
RUN pip install --no-cache-dir -r /tmp/backend-req.txt -r /tmp/bot-req.txt
COPY backend/app ./app
COPY backend/questions_full_735.json backend/dictionary.json ./
COPY bot/bot.py ./bot.py
COPY start.sh ./start.sh
RUN useradd -m appuser
USER appuser
EXPOSE 8000
CMD ["sh", "start.sh"]
