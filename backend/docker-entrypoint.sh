#!/bin/bash
set -e

echo "Waiting for PostgreSQL..."
while ! nc -z ${POSTGRES_SERVER:-db} ${POSTGRES_PORT:-5432}; do
    sleep 0.5
done
echo "PostgreSQL is up"

echo "Waiting for Redis..."
while ! nc -z ${REDIS_HOST:-redis} ${REDIS_PORT:-6379}; do
    sleep 0.5
done
echo "Redis is up"

echo "Running database migrations..."
cd /app
alembic upgrade head

echo "Initializing database..."
python -m app.db.init_db

echo "Starting application..."
exec "$@"
