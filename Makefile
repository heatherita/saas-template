dev:
	APP_ENV_FILE=.env.dev docker compose -f docker-compose.dev.yml up --build
dev-bg:
	APP_ENV_FILE=.env.dev docker compose -f docker-compose.dev.yml up -d --build
dev-down:
	docker compose -f docker-compose.dev.yml down --remove-orphans
dev-wipe:
	docker compose -f docker-compose.dev.yml down -v
prod:
	APP_ENV_FILE=.env.prod docker compose -f docker-compose.prod.yml up -d --build
prod-down:
	docker compose -f docker-compose.prod.yml down --remove-orphans
prod-build:
	APP_ENV_FILE=.env.prod docker compose -f docker-compose.prod.yml build --no-cache
prod-up:
	APP_ENV_FILE=.env.prod docker compose -f docker-compose.prod.yml up
prod-wipe:
	docker compose -f docker-compose.prod.yml down -v
stage:
	APP_ENV_FILE=.env.stage docker compose -f docker-compose.prod.yml up -d --build
stage-down:
	docker compose -f docker-compose.prod.yml down --remove-orphans
stage-build:
	APP_ENV_FILE=.env.stage docker compose -f docker-compose.prod.yml build --no-cache
stage-up:
	APP_ENV_FILE=.env.stage docker compose -f docker-compose.prod.yml up
stage-wipe:
	docker compose -f docker-compose.prod.yml down -v
dev-env:
	APP_ENV_FILE=.env.dev docker compose -f ./docker-compose.dev.yml up -d --force-recreate backend
prod-env:
	APP_ENV_FILE=.env.prod docker compose -f ./docker-compose.prod.yml up -d --force-recreate backend
stage-env:
	APP_ENV_FILE=.env.stage docker compose -f ./docker-compose.prod.yml up -d --force-recreate backend


# --- Database convenience commands -----------------------------------------

DB_CONTAINER = thrift-postgres
DB_USER      = answerbank_thrift
DB_NAME      = answerbank_thrift

psql:
	docker exec -it $(DB_CONTAINER) psql -U $(DB_USER) -d $(DB_NAME)

#cat backend/db/vendor-report.sql | make psql-file > ~/Documents/projects/answerbank/infosys/sql/docs-vendors.csv
psql-file:
	docker exec -i $(DB_CONTAINER) psql -U $(DB_USER) -d $(DB_NAME)

db-shell: psql

db-dump:
	docker exec -t $(DB_CONTAINER) pg_dump -U $(DB_USER) $(DB_NAME) > db_dump.sql

db-restore:
	cat db_dump.sql | docker exec -i $(DB_CONTAINER) psql -U $(DB_USER) -d $(DB_NAME)

db-tables:
	docker exec -it $(DB_CONTAINER) psql -U $(DB_USER) -d $(DB_NAME) -c "\dt"

db-reset:
	docker exec -it $(DB_CONTAINER) psql -U $(DB_USER) -d $(DB_NAME) -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"

# --- Prune commands -----------------------------------------

.PHONY: safe-prune safe-prune-dry

# Safe cleanup: builder cache + dangling images + unused networks.
# Refuses to run unless Postgres is running. Chroma is legacy RAG infrastructure
# and is disabled in the current compose files.
safe-prune:
	@set -eu; \
	db="$(DB_CONTAINER)"; \
	if ! docker ps --format '{{.Names}}' | grep -q "^$${db}$$"; then \
	  echo "Refusing to prune: $${db} (postgres) is not running."; \
	  exit 1; \
	fi; \
	echo "Pruning (safe): builder cache + dangling images + unused networks (no volumes)"; \
	docker builder prune -f; \
	docker image prune -f; \
	docker network prune -f

# Dry run: shows what would be pruned; same safety checks.
safe-prune-dry:
	@set -eu; \
	db="$(DB_CONTAINER)"; \
	if ! docker ps --format '{{.Names}}' | grep -q "^$${db}$$"; then \
	  echo "Refusing to prune: $${db} (postgres) is not running."; \
	  exit 1; \
	fi; \
	echo "Would prune builder cache:"; docker builder prune --dry-run || true; \
	echo "Would prune images:"; docker image prune --dry-run || true; \
	echo "Would prune networks:"; docker network prune --dry-run || true

