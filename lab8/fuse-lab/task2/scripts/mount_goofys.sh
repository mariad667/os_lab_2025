#!/usr/bin/env bash
set -euo pipefail

MNT="${1:-$HOME/mnt/goofys}"
BUCKET="benchmark"
ENDPOINT="http://127.0.0.1:9000"

mkdir -p "$MNT"

if mountpoint -q "$MNT"; then
  fusermount -uz "$MNT" || true
fi

export AWS_ACCESS_KEY_ID=minioadmin
export AWS_SECRET_ACCESS_KEY=minioadmin123

goofys --endpoint "$ENDPOINT" --region us-east-1 "$BUCKET" "$MNT"
echo "goofys mounted at $MNT"