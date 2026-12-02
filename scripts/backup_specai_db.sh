#!/usr/bin/env bash
# Read-only backup of your OLD SpecAI MongoDB database before you ever point anything at it.
# Usage: scripts/backup_specai_db.sh <database-name> [mongodb-uri]
# It only runs `mongodump` (a read operation); it never touches the SpecAI source folder.
set -euo pipefail
DB="${1:?usage: $0 <specai-database-name> [mongodb-uri]}"
URI="${2:-mongodb://localhost:27017}"
OUT="$HOME/specai-backup-$(date +%Y%m%d-%H%M%S)"
command -v mongodump >/dev/null || { echo "mongodump not found. Install: brew install mongodb-database-tools"; exit 1; }
mongodump --uri="$URI" --db="$DB" --out="$OUT"
echo "Backup written to: $OUT"
