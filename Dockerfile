FROM python:3.11-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

FROM python:3.11-slim AS runtime
RUN groupadd -r bot && useradd -r -g bot -d /app bot
WORKDIR /app

COPY --from=builder /root/.local /home/bot/.local
COPY --chown=bot:bot . .

ENV PATH=/home/bot/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER bot
CMD ["python", "-u", "bot.py"]
