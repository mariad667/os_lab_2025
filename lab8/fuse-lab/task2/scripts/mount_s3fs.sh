#!/usr/bin/env bash
set -euo pipefail

MNT="${1:-$HOME/mnt/s3fs}"
BUCKET="benchmark"
ENDPOINT="http://127.0.0.1:9000"

mkdir -p "$MNT"

if mountpoint -q "$MNT"; then
  fusermount -uz "$MNT" || true
fi

s3fs "$BUCKET" "$MNT" \
  -o passwd_file="$HOME/.passwd-s3fs" \
  -o url="$ENDPOINT" \
  -o use_path_request_style \
  -o allow_other \
  -o stat_cache_expire=1 \
  -o kernel_cache \
  -o umask=000 \
  -o uid="$(id -u)" -o gid="$(id -g)"

echo "s3fs mounted at $MNT"
