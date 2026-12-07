FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Zavisnosti se instaliraju pre kopiranja koda, da bi Docker keširao ovaj sloj.
RUN pip install --no-cache-dir pipenv
COPY Pipfile ./
RUN pipenv install --system --skip-lock

COPY . .

EXPOSE 5000
CMD ["python", "run.py"]
