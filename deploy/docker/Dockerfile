FROM python:3.12-slim

WORKDIR /app
COPY . /app

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -m contextdebt doctor || exit 1

CMD ["python", "-c", "from contextdebt.httpapi import serve; serve('0.0.0.0', 8080)"]
