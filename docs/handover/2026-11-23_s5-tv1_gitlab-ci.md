# TV1 · Chuyển tạm sang GitLab, kiểm tra trên máy thay CI (23/11/2026)

Sprint 5. Nhánh `ci/s5-tv1-gitlab-ci`, merge request !1 trên GitLab `hoanbucon/index-beast` (vào `develop`).

## Bối cảnh

Từ khoảng 20:53 UTC 22/11/2026 tài khoản GitHub `HoanBuCon` bị GitHub gắn cờ: profile và mọi repo public trả 404 với người ngoài, GitHub Actions không chạy, VPS không `git fetch` được (clone ẩn danh). Đã gửi form kháng nghị (Reinstatement). Trong lúc chờ:

- Toàn bộ lịch sử đẩy sang **GitLab** `git@gitlab.com:hoanbucon/index-beast.git` (14 nhánh: `main` = `origin/main` 5510914, `develop` 256e285 đã gộp PR #159 ở local, các nhánh feat/fix/docs, hai nhánh TV4). Repo local có thêm remote `gitlab`; `origin` (GitHub) giữ nguyên để đồng bộ lại sau.
- Sao lưu: file bundle `D:\Hoc_Tap\Code\Du_An_Ca_Nhan\Index-Beast-2026-11-23.bundle` (26 ref) và worktree `Elden-Ring-backup-2026-11-23` (nhánh `backup/2026-11-23-develop`).
- Production đang chạy nhánh `release-google` (6ada8ea) đẩy thẳng lên VPS qua SSH; `scripts/deploy.sh` chưa dùng được vì nó fetch từ GitHub.

## Quyết định: kiểm tra trên máy thay vì CI trên GitLab

Đã thử `.gitlab-ci.yml` (commit đầu của nhánh): pipeline bị từ chối ngay, 0 job, vì GitLab.com bắt xác minh danh tính để dùng runner miễn phí; gói Free chỉ khoảng 400 phút/tháng trong khi một lượt (backend + web + bot) tốn khoảng 12-18 phút runner. TV1 chọn **hướng A**: không dùng CI trên GitLab, chạy kiểm tra trên máy và chặn push khi lỗi. Đã xóa `.gitlab-ci.yml` và script chờ service đi kèm để GitLab không tạo pipeline thất bại mỗi lần push.

## Thay đổi

- `scripts/check-all.sh` (Git Bash trên Windows, Linux, macOS): chạy như `.github/workflows/ci.yml`, dừng ở lỗi đầu tiên.
  - backend: `ruff check`, `ruff format --check`, `export_openapi --check`, unit tests qua `coverage run -m pytest` (một lần, không chạy pytest hai lần) và `coverage report` (ngưỡng 60% của `pyproject.toml`).
  - web: `typecheck`, **`npm test`**, `format:check`, `build`. bot: `typecheck`, **`npm test`**, `format:check`. (CI GitHub chưa chạy `npm test` cho web và bot.)
  - Chọn phần: `scripts/check-all.sh backend web`. Tự `npm ci` khi thiếu `node_modules`; báo lỗi rõ khi thiếu `backend/.venv`.
  - Chưa gồm integration tests (cần PostgreSQL/Redis/Qdrant): chạy riêng `cd backend && pytest -m integration`.
- `.githooks/pre-push`: đọc các ref sắp push, so với commit trên remote (nhánh mới: so với `develop` của remote), chỉ chạy `check-all.sh` cho phần có file đổi (`backend/` hoặc `docs/api/openapi.json` → backend; `web/`; `bot/`). Chỉ đổi tài liệu hay xóa nhánh thì bỏ qua.
  - Bật cho từng clone: `git config core.hooksPath .githooks`. Tắt: `git config --unset core.hooksPath`. Bỏ qua một lần: `git push --no-verify`.
- `docs/quy_uoc.md` mục 6: thêm quy tắc chạy `check-all.sh` và bật hook khi CI không chạy được.

## Kiểm tra (đã chạy trên máy TV1)

| Lệnh | Kết quả |
|---|---|
| `bash -n` hai script | đạt |
| `scripts/check-all.sh` (cả ba phần) | đạt: backend 1086 passed + coverage, web 102/102 + build, bot đạt |
| Hook, nhánh chỉ đổi `docs/` + `scripts/` | bỏ qua kiểm tra, thoát 0 |
| Hook, xóa nhánh | bỏ qua, thoát 0 |
| Hook, thay đổi chạm backend + web + bot | chạy đủ ba phần, ĐẠT sau 83 s |

## Chưa làm

- Mỗi thành viên phải tự bật hook trên clone của mình (git không cho bật hook từ repo).
- Integration tests không nằm trong hook; chạy tay trước khi merge thay đổi đụng DB/Qdrant.
- `scripts/deploy.sh` vẫn fetch từ `origin` (GitHub): cần cho nó chọn nguồn khác nếu GitHub còn bị khóa lâu.
- Bảo vệ nhánh `main`/`develop`, nhánh mặc định `develop`, chuyển project GitLab về Private, mời thành viên: làm trong Settings của GitLab.
- Khi GitHub gỡ cờ: đồng bộ các nhánh làm trên GitLab về GitHub, chạy lại CI cho PR #159.
