#!/usr/bin/env bash
set -euo pipefail

# 1. MinIO
export MINIO_ROOT_USER=minioadmin
export MINIO_ROOT_PASSWORD=minioadmin123
mkdir -p ~/minio-data

if pgrep -x minio >/dev/null; then
  echo "[minio] already running"
else
  nohup ~/go/bin/minio server ~/minio-data \
    --address ':9000' --console-address ':9001' \
    > ~/minio.log 2>&1 &
  echo "[minio] started, waiting for health..."
  for i in $(seq 1 20); do
    if curl -sf http://127.0.0.1:9000/minio/health/live >/dev/null; then
      echo "[minio] OK"
      break
    fi
    sleep 0.5
  done
fi

# 2. Бакет (идемпотентно)
~/go/bin/mc alias set local http://127.0.0.1:9000 minioadmin minioadmin123 >/dev/null
~/go/bin/mc mb -p local/benchmark >/dev/null 2>&1 || true
echo "[mc] bucket:"; ~/go/bin/mc ls local

# 3. Credentials для s3fs
if [ ! -f ~/.passwd-s3fs ]; then
  echo 'minioadmin:minioadmin123' > ~/.passwd-s3fs
  chmod 600 ~/.passwd-s3fs
fi

# 4. Монтирование
./scripts/mount_s3fs.sh
./scripts/mount_goofys.sh

echo
echo "=== mount status ==="
mount | grep -E 's3fs|goofys' || echo "(nothing mounted!)"
