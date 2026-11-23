# TV1 · Chuyển tạm sang GitLab và CI trên GitLab (23/11/2026)

Sprint 5. Nhánh `ci/s5-tv1-gitlab-ci` trên GitLab `hoanbucon/index-beast`.

## Bối cảnh

Từ khoảng 20:53 UTC 22/11/2026 tài khoản GitHub `HoanBuCon` bị GitHub gắn cờ: profile và mọi repo public trả 404 với người ngoài, GitHub Actions không chạy, VPS không `git fetch` được (clone ẩn danh). Đã gửi form kháng nghị (Reinstatement). Trong lúc chờ:

- Toàn bộ lịch sử đẩy sang **GitLab** `git@gitlab.com:hoanbucon/index-beast.git` (14 nhánh: `main` = `origin/main` 5510914, `develop` 256e285 đã gộp PR #159 ở local, các nhánh feat/fix/docs, hai nhánh TV4). Repo local có thêm remote `gitlab`; `origin` (GitHub) giữ nguyên để đồng bộ lại sau.
- Sao lưu: file bundle `D:\Hoc_Tap\Code\Du_An_Ca_Nhan\Index-Beast-2026-11-23.bundle` (26 ref) và worktree `Elden-Ring-backup-2026-11-23` (nhánh `backup/2026-11-23-develop`).
- Production đang chạy nhánh `release-google` (6ada8ea) đẩy thẳng lên VPS qua SSH; `scripts/deploy.sh` chưa dùng được vì nó fetch từ GitHub.

## Thay đổi

- `.gitlab-ci.yml`: ba job tương đương `.github/workflows/ci.yml`:
  - `backend`: `python:3.11.9-bookworm` và các service `postgres:18.6-bookworm`, `redis:8.10.2-alpine`, `qdrant/qdrant:v1.19.2` (alias `postgres`, `redis`, `qdrant`; biến `*_HOST`/`*_PORT` trỏ vào alias). Chạy ruff, format check, `export_openapi --check`, unit tests, coverage RAG lõi, chờ service rồi integration tests.
  - `web`: `node:24.22.0-bookworm-slim`, `npm ci`, `format:check`, **`npm test`**, `build`.
  - `bot`: như web nhưng `typecheck` thay cho build.
  - **Thêm `npm test` cho web và bot**, mà CI GitHub chưa có.
  - Chạy cho merge request và push lên `main`/`develop`; nhánh có MR mở chỉ chạy pipeline của MR; commit mới huỷ pipeline cũ.
- `backend/scripts/wait_for_services.py`: chờ các cổng `host:port` mở (mặc định tối đa 60 s) trước integration tests, vì GitLab khởi động service song song với job. Test: `backend/tests/unit/test_wait_for_services.py` (4 test).

## Kiểm tra

| Lệnh | Kết quả |
|---|---|
| `ruff check`, `ruff format --check` | đạt |
| `pytest tests/unit` | 1090 passed |
| Parse `.gitlab-ci.yml` bằng PyYAML | 3 job: backend, web, bot |
| Pipeline trên GitLab | xem kết quả trong merge request của nhánh này |

## Chưa làm

- Runner dùng chung của GitLab.com có thể yêu cầu xác minh danh tính (số điện thoại hoặc thẻ) trước khi chạy pipeline đầu tiên.
- Bảo vệ nhánh `main`/`develop`, đặt nhánh mặc định `develop`, chuyển project về Private (đang Public), mời thành viên: làm trong Settings của GitLab.
- `scripts/deploy.sh` vẫn fetch từ `origin` (GitHub): cần cho nó chọn nguồn (remote GitLab hoặc push qua SSH) nếu GitHub còn bị khoá lâu.
- Khi GitHub gỡ cờ: đồng bộ các nhánh làm trên GitLab về GitHub, chạy lại CI cho PR #159.
