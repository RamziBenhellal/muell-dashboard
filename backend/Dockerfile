FROM python:3.13-slim

WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Erst die Abhängigkeiten: Docker kann diese Schicht wiederverwenden.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Nicht als root laufen.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
# Render gibt den Port über PORT vor, lokal gilt 8000.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]