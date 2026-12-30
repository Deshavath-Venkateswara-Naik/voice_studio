#!/usr/bin/env bash
# Starts VoiceStudio and the Telugu TTS API, then sets up the model. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"

# OMNIVOICE_API_KEY is internal (API to VoiceStudio); TTS_API_KEY is the one your apps send.
mkdir -p results
touch .env && chmod 600 .env
for name in OMNIVOICE_API_KEY TTS_API_KEY; do
  grep -q "^$name=" .env || echo "$name=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')" >> .env
done
docker compose up -d

echo "Waiting for VoiceStudio..."
for _ in $(seq 90); do
  status=$(curl -sf http://127.0.0.1:8000/health || true)
  if [[ $status == *'"voicestudio":"up"'* ]]; then
    docker compose exec api python3 setup_model.py
    echo "Ready: http://127.0.0.1:8000/docs"
    exit 0
  fi
  sleep 2
done
echo "Not ready after 3 minutes. Check: docker compose logs" >&2
exit 1
