# TV1 · Kịch bản quay video mô phỏng deploy (03/12/2026)

## Bối cảnh

Giảng viên yêu cầu quay video mô phỏng lại quá trình deploy. Production đã chuyển sang VPS mới (27.71.17.100) và chạy ổn định;
database và dữ liệu đã ingest phải giữ nguyên, không index lại (~90 phút).

## Thay đổi

- `docs/demo-deploy.md`: kịch bản 7 cảnh (máy dev → VPS → `deploy.sh` → nạp dữ liệu mô phỏng → kiểm tra → dùng thử → rollback),
  danh sách lệnh không được chạy khi quay, cách xử lý sự cố.
- `scripts/ingest-demo.sh`: chạy `ingest.chunk.load_full --validate-only` và `ingest index --dry-run` cho từng bản chunk
  (cả hai dừng trước khi ghi PostgreSQL/Qdrant, đã đọc mã: `load_full.load` trả về sớm khi `validate_only`, `indexing.run_cli`
  trả về trước khi tạo encoder khi `dry_run`), rồi in số `documents`/`chunks` và số điểm Qdrant đang phục vụ.

## Đã kiểm tra

- `bash -n scripts/ingest-demo.sh` (cú pháp). Máy soạn không có shellcheck.
- **Chưa chạy trên VPS mới**: SSH key mới có passphrase, chưa mở khóa trong phiên làm việc. Cần chạy thử `scripts/ingest-demo.sh`
  một lần trước khi quay (đặc biệt: `load_full --validate-only` cần thư mục raw/crawl gốc để kiểm provenance, phải có trên VPS mới).

## Việc còn lại

- Chạy thử kịch bản trên VPS mới trước buổi quay (mục 2 của `docs/demo-deploy.md`).
