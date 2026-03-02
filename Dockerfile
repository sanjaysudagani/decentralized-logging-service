FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt requirements.txt
RUN python -m pip install --upgrade pip && pip install -r requirements.txt

COPY app app
COPY data data
COPY .env.example .env.example

EXPOSE 8000

CMD ["python", "-m", "app.main"]
