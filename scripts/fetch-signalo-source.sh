#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

VERSION="${1:-1.0.0}"
DESTINATION="${2:?Destination required}"

: "${AWS_CI_SOURCE_BUCKET:?Source bucket required}"

DESCRIPTOR="$ROOT/releases/$VERSION.json"

test -f "$DESCRIPTOR"

KEY="$(jq -er '.source.key' "$DESCRIPTOR")"
VERSION_ID="$(jq -er '.source.version_id' "$DESCRIPTOR")"
SHA256="$(jq -er '.source.sha256' "$DESCRIPTOR")"
SIZE="$(jq -er '.source.size_bytes' "$DESCRIPTOR")"
REGION="$(jq -er '.source.region' "$DESCRIPTOR")"

mkdir -p "$DESTINATION"

ARCHIVE="$DESTINATION/signalo-$VERSION.zip"

aws s3api get-object \
  --bucket "$AWS_CI_SOURCE_BUCKET" \
  --key "$KEY" \
  --version-id "$VERSION_ID" \
  --region "$REGION" \
  "$ARCHIVE" > /dev/null

echo "PASS: Archive telechargee depuis S3"

test "$(stat -c '%s' "$ARCHIVE")" = "$SIZE"

echo "PASS: Taille de l'archive"

printf '%s  %s\n' "$SHA256" "$ARCHIVE" \
  | sha256sum --check --status

echo "PASS: Integrite SHA256"

unzip -tq "$ARCHIVE" > /dev/null

echo "PASS: Integrite ZIP"

echo "PASS: Source Signalo validee"
