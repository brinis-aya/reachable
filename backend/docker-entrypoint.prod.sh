#!/bin/sh
# Production entrypoint: run pending migrations before serving, so a
# deploy never starts against a stale schema. Dev keeps running
# `alembic upgrade head` by hand (see README) -- this script is only
# wired up via docker-compose.prod.yml's `command:` override.
set -e
alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
