FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Zavisnosti se instaliraju pre kopiranja koda, da bi Docker keširao ovaj sloj.
RUN pip install --no-cache-dir pipenv
# --deploy: koriste se tačne verzije iz Pipfile.lock (iste kao kod svih u timu)
COPY Pipfile Pipfile.lock ./
RUN pipenv install --system --deploy

COPY . .

EXPOSE 5000
# Pri svakom pokretanju baza se dovodi na poslednju migraciju, pa se pali server.
CMD ["sh", "-c", "flask --app run.py db upgrade && python run.py"]
