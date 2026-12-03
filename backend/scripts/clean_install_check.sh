#!/usr/bin/env bash
# День 2/5. Проверка чистой установки: «клонировать → docker compose up → pytest» за ≤ 15 минут по README.
# Запуск из любой папки: ./clean_install_check.sh <URL репозитория> [branch-or-tag]
# Если ref не передан, клонируется default branch. В CI передаётся branch текущего PR.
# Предполагает: сервис в docker-compose.yml называется backend и слушает порт 8000 (GET /health).
set -euo pipefail
REPO="${1:?укажите URL репозитория}"
REF="${2:-${GIT_REF:-}}"
WORK="$(mktemp -d)"; START=$(date +%s)
cleanup() { [ -d "$WORK/repo" ] && (cd "$WORK/repo" && docker compose down -v >/dev/null 2>&1); rm -rf "$WORK"; return 0; }
trap cleanup EXIT
trap 'echo "РЕЗУЛЬТАТ: НЕ ПРОЙДЕНО"' ERR
echo "[1/4] clone → $WORK"
if [ -n "$REF" ]; then
  git clone --quiet --single-branch --branch "$REF" "$REPO" "$WORK/repo"
else
  git clone --quiet "$REPO" "$WORK/repo"
fi
cd "$WORK/repo"
echo "[2/4] .env из примера"; cp .env.example .env
# CI-only signing secret. Never used on a deployed stand or copied from production.
if grep -q '^BOT_TOKEN=' .env; then
  sed -i 's/^BOT_TOKEN=.*/BOT_TOKEN=ci-clean-install-test-token/' .env
else
  printf '\nBOT_TOKEN=ci-clean-install-test-token\n' >> .env
fi
echo "[3/4] docker compose up"; docker compose up -d --build
ok=0; for _ in $(seq 1 30); do curl -fsS http://localhost:8000/health >/dev/null 2>&1 && { ok=1; break; } || sleep 2; done
[ "$ok" = 1 ] || { echo "ОШИБКА: /health не ответил за 60 с"; false; }
curl -fsS http://localhost:8000/health; echo
echo "[4/4] pytest"; docker compose exec -T backend pytest -q
ELAPSED=$(( $(date +%s) - START ))
echo "Время: ${ELAPSED} c (порог 900 c)"
[ "$ELAPSED" -le 900 ] && echo "РЕЗУЛЬТАТ: ПРОЙДЕНО" || { echo "РЕЗУЛЬТАТ: ПРЕВЫШЕН ЛИМИТ"; exit 1; }
