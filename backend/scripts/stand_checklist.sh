#!/usr/bin/env bash
# Проверка стенда: HTTPS, /health, заполненный справочник, защита API, секреты и backup.
# STAND_URL=https://... (необязательно) [REPO_DIR=.] [PG_DUMP_CMD="pg_dump ..."] ./stand_checklist.sh
# Без STAND_URL выполняются локальные проверки репозитория и файлов; сетевые проверки пропускаются.
set -uo pipefail
URL="${STAND_URL:-}"
REPO="${REPO_DIR:-.}"
FAIL=0

ok() { echo "[ OK ] $1"; }
bad() { echo "[FAIL] $1"; FAIL=1; }

if [ -n "$URL" ]; then
  [[ "$URL" == https://* ]] && ok "адрес стенда по HTTPS" || bad "адрес стенда не HTTPS"
  curl -fsS --max-time 10 "$URL/health" | grep -q '"ok"' && ok "/health отвечает 200" || bad "/health не отвечает"

  if DIRECTIONS=$(curl -fsS --max-time 10 "$URL/directions") &&
    printf '%s' "$DIRECTIONS" | python3 -c 'import json,sys; actual=set(json.load(sys.stdin)); expected={"Разработка","Дизайн","Маркетинг","Аналитика"}; raise SystemExit(0 if actual == expected else 1)'; then
    ok "справочник содержит четыре направления"
  else
    bad "справочник направлений пуст или неполон; проверьте scripts.seed_skills"
  fi

  if SKILLS=$(curl -fsS --max-time 10 --get --data-urlencode "query=Python" "$URL/skills") &&
    printf '%s' "$SKILLS" | python3 -c 'import json,sys; rows=json.load(sys.stdin); raise SystemExit(0 if any(x.get("name")=="Python" and x.get("direction")=="Разработка" for x in rows) else 1)'; then
    ok "поиск навыка Python работает"
  else
    bad "навык Python не найден в справочнике"
  fi

  curl -sS -o /dev/null -w '%{http_code}' --max-time 10 "$URL/me" | grep -q 401 && ok "запрос без токена → 401" || bad "защищённый адрес открыт без токена"
  curl -sS --max-time 10 "$URL/me" | grep -qiE 'traceback|File "' && bad "в ответе об ошибке виден стек" || ok "ответ об ошибке без стека"
else
  echo "[SKIP] сетевые проверки стенда: STAND_URL не задан"
fi

if git -C "$REPO" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git -C "$REPO" ls-files | grep -E '(^|/)[.]env$' >/dev/null && bad ".env попал в репозиторий" || ok ".env не отслеживается git"
  git -C "$REPO" check-ignore -q .env && ok ".env в .gitignore" || bad ".env не в .gitignore"
  git -C "$REPO" log -p --all -S"BOT_TOKEN=" --oneline 2>/dev/null | grep -E '^[+]BOT_TOKEN=[0-9]+:' >/dev/null && bad "токен бота найден в истории git" || ok "токен бота не найден в истории git"

  if [ -f "$REPO/.env" ]; then
    PERM=$(stat -c '%a' "$REPO/.env")
    [[ "$PERM" =~ ^(600|640|400)$ ]] && ok "права на .env: $PERM" || bad "права на .env слишком широкие: $PERM (нужно 600)"
  fi
else
  bad "REPO_DIR не является Git-репозиторием: $REPO"
fi

if [ -n "${PG_DUMP_CMD:-}" ]; then
  OUT=$(mktemp)
  eval "$PG_DUMP_CMD" > "$OUT" 2>/dev/null
  [ -s "$OUT" ] && ok "pg_dump создаёт непустой файл ($(wc -c <"$OUT") байт)" || bad "pg_dump не создал файл"
  rm -f "$OUT"
fi

echo "ИТОГ: $([ "$FAIL" -eq 0 ] && echo ПРОЙДЕНО || echo ЕСТЬ ЗАМЕЧАНИЯ)"
exit "$FAIL"
