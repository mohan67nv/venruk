#!/usr/bin/env bash
# P-07 Wave 6 — container image signature verification (cosign when available).
set -euo pipefail

IMAGE="${1:?Usage: verify_image_signature.sh <image-ref>}"
SIG_KEY="${VENRUK_COSIGN_PUBLIC_KEY:-}"

if ! command -v cosign >/dev/null 2>&1; then
  echo "cosign not installed — document manual verification for: $IMAGE"
  exit 0
fi

if [ -z "$SIG_KEY" ]; then
  echo "VENRUK_COSIGN_PUBLIC_KEY unset — skipping cosign verify for $IMAGE"
  exit 0
fi

cosign verify --key "$SIG_KEY" "$IMAGE"
echo "Image signature OK: $IMAGE"
