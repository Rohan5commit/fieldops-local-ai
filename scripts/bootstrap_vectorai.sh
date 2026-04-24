#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p var/vectorai-data
if docker ps --format '{{.Names}}' | grep -q '^vectoraidb$'; then
  echo 'vectoraidb already running'
elif docker ps -a --format '{{.Names}}' | grep -q '^vectoraidb$'; then
  docker start vectoraidb >/dev/null
else
  docker run -d \
    --name vectoraidb \
    -p 50051:50051 \
    -v "$(pwd)/var/vectorai-data:/data" \
    williamimoh/actian-vectorai-db:1.0b >/dev/null
fi
python - <<'PY'
import time
from cortex import CortexClient
for _ in range(30):
    try:
        with CortexClient('localhost:50051') as client:
            print(client.health_check())
            break
    except Exception:
        time.sleep(1)
else:
    raise SystemExit('Actian VectorAI DB did not become healthy in time')
PY
