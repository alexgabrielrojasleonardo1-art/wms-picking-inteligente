#!/bin/sh
set -e

if [ -n "${POSTGRES_HOST}" ]; then
  echo "Esperando disponibilidad de PostgreSQL en ${POSTGRES_HOST}:${POSTGRES_PORT:-5432}..."
  python - <<'EOF'
import os
import socket
import time

host = os.environ.get("POSTGRES_HOST", "postgres")
port = int(os.environ.get("POSTGRES_PORT", "5432"))

for _ in range(30):
    try:
        with socket.create_connection((host, port), timeout=2):
            print("PostgreSQL disponible.")
            break
    except OSError:
        time.sleep(1)
else:
    raise SystemExit("No fue posible establecer conexion TCP con PostgreSQL.")
EOF
fi

exec "$@"
