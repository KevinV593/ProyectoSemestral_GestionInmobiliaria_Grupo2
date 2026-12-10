FROM node:22-alpine AS assets
WORKDIR /assets
RUN npm install --no-audit --no-fund bootstrap@5.3.8 @fontsource-variable/dm-sans@5
RUN mkdir -p /doma-assets/bootstrap /doma-assets/dm-sans/files \
    && cp node_modules/bootstrap/dist/css/bootstrap.min.css /doma-assets/bootstrap/ \
    && cp node_modules/bootstrap/dist/js/bootstrap.bundle.min.js /doma-assets/bootstrap/ \
    && cp node_modules/bootstrap/LICENSE /doma-assets/bootstrap/ \
    && cp node_modules/@fontsource-variable/dm-sans/index.css node_modules/@fontsource-variable/dm-sans/LICENSE /doma-assets/dm-sans/ \
    && cp node_modules/@fontsource-variable/dm-sans/files/*.woff2 /doma-assets/dm-sans/files/

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --system --user-group doma \
    && install -d -o doma -g doma /srv/static /srv/pdfs \
    && touch /srv/static/.volume /srv/pdfs/.volume
COPY backend/requirements-exportacion.txt .
RUN pip install --no-cache-dir --timeout 15 --retries 2 -r requirements-exportacion.txt
COPY backend/ /app/backend/
COPY frontend/ /app/frontend/
COPY --from=assets /doma-assets/ /app/frontend/static/vendor/
USER doma
CMD ["sh", "-ec", "python manage.py migrate --noinput && python manage.py collectstatic --noinput && exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2"]
