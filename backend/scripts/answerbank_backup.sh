#!/usr/bin/env bash
# Weekly SaaS portal backup.
set -euo pipefail

ENV_FILE="${1:-${ENV_FILE:-/home/appuser/.env.config.prod}}"

if [ "$#" -ne 1 ]; then
  echo "Usage: bash /usr/local/bin/saas_portal_backup.sh /home/appuser/.env.config.<dev|prod>"
  exit 1
fi

# export vars from the env file (lines KEY=VALUE)
set -a
. "$ENV_FILE"
set +a

# --- load env ---
ENV_FILE_IN=$1
ENV_FILE="${ENV_FILE_IN:-/home/appuser/.env.config.prod}"
if [ -f "$ENV_FILE" ]; then
  # export all vars from .env (lines like KEY=VALUE; ignores comments/blank)
  echo "[portal-backup] INFO: env file found: $ENV_FILE"
  set -a
  # shellcheck disable=SC1090
  . "$ENV_FILE"
  set +a
else
  echo "[portal-backup] WARN: env file not found: $ENV_FILE (using defaults where possible)"
fi

# --- required/optional vars (with sane defaults) ---
ENV="${APP_CONFIG:-dev}"                                    # prod|dev
AWS_DEFAULT_REGION="${AWS_DEFAULT_REGION:-us-east-2}" # must match your bucket region
BACKUP_BUCKET="${BACKUP_BUCKET:-saas-portal-backup}"  # S3 bucket for backups

BASE="${BASE:-/home/appuser/etc}"  
# container, dbname, username - tune if needed
PG_CONTAINER="${PG_CONTAINER:-saas-portal-postgres}"
PG_DB="${PG_DB:-saas_portal}"
PG_USER="${PG_USER:-saas_portal}"
# RAG_DIR="${RAG_DIR:-${BASE}/rag}"
LOG_FILE="${LOG_FILE:-/home/appuser/etc/log/info.log}" # optional
INCLUDE_LOGS="${INCLUDE_LOGS:-false}"                 # "true" to upload tail of logs

# --- run ---
TS=$(date -u +%Y%m%dT%H%M%SZ)
PREFIX="ec2-${ENV}/${TS}"
WORK="/tmp/portal_backup_${TS}"
mkdir -p "$WORK"

echo "[portal-backup] start ${TS} env=${ENV} region=${AWS_DEFAULT_REGION} bucket=${BACKUP_BUCKET}"


# dump into WORK
echo "[portal-backup] dumping postgres DB '${PG_DB}' from container '${PG_CONTAINER}'"
docker exec "${PG_CONTAINER}" \
    pg_dump -U "${PG_USER}" "${PG_DB}" \
    | gzip > "${WORK}/postgres_${TS}.sql.gz"
aws s3 cp "${WORK}/postgres_${TS}.sql.gz" "s3://${BACKUP_BUCKET}/${PREFIX}/"

# 2) RAG per-domain (chroma + prompts)
# if [ -d "$RAG_DIR" ]; then
#   find "$RAG_DIR" -mindepth 1 -maxdepth 1 -type d | while read -r DOMAIN_DIR; do
#     DOMAIN_NAME=$(basename "$DOMAIN_DIR")
#     TAR="${WORK}/rag_${DOMAIN_NAME}_${TS}.tar.gz"
#     tar -C "$RAG_DIR" -czf "$TAR" "$DOMAIN_NAME"
#     aws s3 cp "$TAR" "s3://${BACKUP_BUCKET}/${PREFIX}/rag/"
#   done
# else
#   echo "[ab-backup] WARN: rag dir not found: $RAG_DIR"
# fi

CHROMA_VOL="chroma_data"
CHROMA_TAR="${WORK}/chroma_volume_${TS}.tar.gz"
echo "[ab-backup] dumping Chroma volume '${CHROMA_VOL}'"
docker run --rm \
  -v ${CHROMA_VOL}:/data:ro \
  -v ${WORK}:/backup \
  alpine sh -lc 'cd /data && tar -czf /backup/chroma_volume_'${TS}'.tar.gz .'
  aws s3 cp "$CHROMA_TAR" "s3://${BACKUP_BUCKET}/${PREFIX}/rag/"

# 3) Optional: logs
if [ "$INCLUDE_LOGS" = "true" ] && [ -f "$LOG_FILE" ]; then
  tail -n 5000 "$LOG_FILE" | gzip > "${WORK}/info_${TS}.log.gz" || true
  aws s3 cp "${WORK}/info_${TS}.log.gz" "s3://${BACKUP_BUCKET}/${PREFIX}/logs/" || true
fi

rm -rf "$WORK"
echo "[ab-backup] done ${TS}"
