#!/usr/bin/env bash
# Mô phỏng bước nạp dữ liệu khi quay video deploy, KHÔNG ghi gì vào PostgreSQL hay Qdrant.
# Chạy đúng hai lệnh của lần nạp thật nhưng ở chế độ kiểm tra:
#   ingest.chunk.load_full --validate-only   đọc và kiểm tra chunk + provenance, dừng trước khi ghi PostgreSQL
#   ingest index --dry-run                   đọc chunks.jsonl, áp chính sách nạp, dừng trước khi tạo vector và ghi Qdrant
# rồi in số liệu của dữ liệu thật đang phục vụ. Nạp thật (mất ~90 phút): docs/handover/2026-11-22_s5-tv1_deploy-production.md
#
#   scripts/ingest-demo.sh
# Giống lần nạp thật (22/11): PostgreSQL chỉ nhận bản chunk đầy đủ s4-wiki-release (load_full từ chối gói bổ sung, định dạng
# khác); Qdrant nhận cả bản đầy đủ lẫn gói bổ sung s5-origins-addon. Đổi bằng PG_RUNS / QDRANT_RUNS.
# Hướng dẫn quay video: docs/demo-deploy.md. Phụ trách: TV1 · [S6] Video mô phỏng deploy
set -euo pipefail
cd "$(dirname "$0")/.."

C=(docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile app)
PG_RUNS=${PG_RUNS:-"s4-wiki-release"}
QDRANT_RUNS=${QDRANT_RUNS:-"s4-wiki-release s5-origins-addon"}
COLLECTION=$(grep -E '^RAG_COLLECTION=' .env 2>/dev/null | tail -n1 | cut -d= -f2- | tr -d "\"'" || true)
COLLECTION=${COLLECTION:-lore_chunks}

step() { printf '\n==> %s\n' "$*"; }
die() { echo "LỖI: $*" >&2; exit 1; }

[ -n "$("${C[@]}" ps -q --status running api 2>/dev/null)" ] || die "api chưa chạy. Deploy trước: scripts/deploy.sh"

for run in $PG_RUNS $QDRANT_RUNS; do
  [ -f "backend/data/chunk_runs/$run/chunks.jsonl" ] || die "Không thấy backend/data/chunk_runs/$run/chunks.jsonl"
done

for run in $PG_RUNS; do
  step "PostgreSQL ← $run: kiểm tra tài liệu và chunk (--validate-only, không ghi)"
  "${C[@]}" run --rm -T api python -m ingest.chunk.load_full "data/chunk_runs/$run" --validate-only
done

for run in $QDRANT_RUNS; do
  step "Qdrant ← $run: kiểm tra chính sách nạp (--dry-run, không tạo vector)"
  "${C[@]}" run --rm -T api python -m ingest index --input "data/chunk_runs/$run/chunks.jsonl" \
    --policy pilot --languages en --collection "$COLLECTION" --dry-run
done

step "Dữ liệu đang phục vụ: PostgreSQL"
"${C[@]}" exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "
  SELECT (SELECT count(*) FROM documents) AS documents, (SELECT count(*) FROM chunks) AS chunks"'

step "Dữ liệu đang phục vụ: Qdrant"
"${C[@]}" exec -T api python - "$COLLECTION" <<'PY'
import json, sys, urllib.request

name = sys.argv[1]
with urllib.request.urlopen(f"http://qdrant:6333/collections/{name}", timeout=10) as r:
    info = json.load(r)["result"]
print(f"collection {name}: {info['points_count']} điểm, trạng thái {info['status']}")
PY
