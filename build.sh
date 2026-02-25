#!/usr/bin/env bash

set -e  # detener si hay error

echo "🔹 Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo "🔹 Installing Node dependencies..."
npm install

echo "🔹 Building Tailwind CSS..."
npx tailwindcss -i ./app/static/src/input.css -o ./app/static/css/output.css --minify


if [ "$INIT_DB" = "true" ]; then
  echo "🔹 Initializing database..."
  # python scripts/init_db.py
  python.exe -m app.scripts_data.create_and_load_data
fi

echo "🔹 Build completed successfully."
