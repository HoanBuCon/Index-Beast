#!/usr/bin/env bash
# Chạy trên máy các bước kiểm tra như CI (.github/workflows/ci.yml), dừng ở lỗi đầu tiên. Dùng thay CI khi GitHub Actions
# không chạy được (tài khoản GitHub bị gắn cờ từ 22/11/2026). Chạy được trên Git Bash (Windows), Linux, macOS.
#
#   scripts/check-all.sh                  backend + web + bot
#   scripts/check-all.sh backend web      chỉ các phần nêu tên
#
# Chưa gồm integration tests (cần PostgreSQL/Redis/Qdrant đang chạy): chạy riêng `cd backend && pytest -m integration`
# khi đã bật `docker compose up -d postgres qdrant redis`.
# Hook pre-push (.githooks/pre-push) gọi script này cho các phần có file thay đổi.
# Phụ trách: TV1 · [S5] Kiểm tra trên máy thay CI
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD

parts=("$@")
[ ${#parts[@]} -gt 0 ] || parts=(backend web bot)

step() { printf '\n==> %s\n' "$*"; }
fail() { printf '\nLỖI: %s\n' "$*" >&2; exit 1; }

python_bin() {
  for p in backend/.venv/Scripts/python.exe backend/.venv/bin/python; do
    [ -x "$ROOT/$p" ] && { echo "$ROOT/$p"; return; }
  done
  fail "Không thấy backend/.venv. Tạo venv và cài: pip install -r requirements-dev.txt -c constraints.txt (backend/README)."
}

check_backend() {
  local py; py=$(python_bin)
  cd "$ROOT/backend"
  step "backend: ruff check";            "$py" -m ruff check .
  step "backend: ruff format --check";   "$py" -m ruff format --check .
  step "backend: hợp đồng OpenAPI";      "$py" -m scripts.export_openapi --check
  # coverage chạy luôn bộ unit test (pytest mặc định bỏ marker integration), không chạy pytest hai lần
  step "backend: unit tests + coverage"; "$py" -m coverage run -m pytest -q
  "$py" -m coverage report >/dev/null || fail "coverage module RAG lõi dưới ngưỡng (xem: cd backend && coverage report)"
}

check_node() { # $1 = web | bot
  cd "$ROOT/$1"
  [ -d node_modules ] || { step "$1: npm ci"; npm ci --no-audit --no-fund; }
  step "$1: typecheck";       npm run typecheck
  step "$1: test";            npm test
  step "$1: prettier --check"; npm run format:check
  if [ "$1" = web ]; then step "web: build"; npm run build >/dev/null; fi
}

started=$SECONDS
for part in "${parts[@]}"; do
  case "$part" in
    backend) check_backend ;;
    web|bot) check_node "$part" ;;
    *) fail "Không biết phần '$part' (chọn: backend, web, bot)" ;;
  esac
done
printf '\nĐẠT: %s (%ss)\n' "${parts[*]}" "$((SECONDS - started))"
