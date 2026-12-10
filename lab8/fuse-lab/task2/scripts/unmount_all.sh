cat > scripts/unmount_all.sh <<'EOF'
#!/usr/bin/env bash
set -uo pipefail
for m in "$HOME/mnt/s3fs" "$HOME/mnt/goofys"; do
  if mountpoint -q "$m"; then
    fusermount -uz "$m" || true
    echo "unmounted $m"
  fi
done
EOF