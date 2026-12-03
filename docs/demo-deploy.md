# Quay video mô phỏng quá trình deploy

Kịch bản quay lại quá trình deploy IndexBeast lên VPS production, theo yêu cầu của giảng viên. Mục tiêu: người xem thấy đủ các bước
(mã nguồn → kiểm tra → tải dữ liệu → build → khởi động → nạp dữ liệu → kiểm tra sau deploy) mà **không mất database và dữ liệu đã ingest**,
không phải chờ index lại ~90 phút.

Cách làm: deploy thật bằng `scripts/deploy.sh` (chỉ build lại image và tạo lại container, volume PostgreSQL/Qdrant/Redis giữ nguyên),
còn bước nạp dữ liệu chạy `scripts/ingest-demo.sh`: cùng hai lệnh của lần nạp thật nhưng ở chế độ kiểm tra, không ghi gì.

Quy trình deploy đầy đủ (lần đầu, rollback, backup): [`production.md`](production.md).

## 1. Không được làm khi quay

| Lệnh | Hậu quả |
|---|---|
| `docker compose ... down -v`, `docker volume rm`, `docker system prune --volumes` | Mất toàn bộ PostgreSQL (tài khoản, hội thoại) và Qdrant (34.138 vector), phải index lại ~90 phút |
| `python -m ingest.chunk.load_full <dir>` (không có `--validate-only`) | Ghi đè tài liệu và chunk trong PostgreSQL |
| `python -m ingest index ...` (không có `--dry-run`) | Tạo lại vector cho cả corpus (~90 phút, container chạm ~3 GiB RAM) |
| `scripts/fetch-data.sh` (không có `--demo`) | Tải lại đủ 17 GB (cần đủ chỗ trống trên đĩa) và giải nén đè lên `backend/data` |
| Xóa `backend/data`, `backend/models` | Mất dữ liệu nguồn và model |
| `cat .env`, `docker compose config`, `env` | Lộ secret lên video |

`docker compose ... down` (không có `-v`) và `up -d --build` thì an toàn: dữ liệu nằm trong volume, không nằm trong container.

## 2. Chuẩn bị (không quay)

1. Merge MR phát hành vào `main` trên GitLab (TV1 quyết định).
2. Mở khóa SSH key một lần cho cả buổi quay, để không phải gõ passphrase trên hình. Dòng đầu chỉ cần một lần, trong PowerShell
   chạy quyền Administrator; dòng sau chạy trong PowerShell thường, nhập passphrase một lần:

   ```powershell
   Set-Service ssh-agent -StartupType Manual; Start-Service ssh-agent
   ssh-add "$HOME\.ssh\indexbeast-prod"
   ```

3. Trên VPS, kiểm tra trạng thái trước khi quay:

   ```bash
   cd ~/Index-Beast
   git remote -v            # origin phải là GitLab: git@gitlab.com:hoanbucon/index-beast.git hoặc https://gitlab.com/...
   git status --short       # phải trống: deploy.sh từ chối chạy khi có thay đổi chưa commit
   git branch --show-current   # main
   ls backend/data/chunk_runs  # có s4-wiki-release và s5-origins-addon (cho cảnh nạp dữ liệu)
   ```

   Đang ở nhánh khác (vd. `develop`) thì chuyển về `main` trước buổi quay: `scripts/deploy.sh main`.
   `origin` còn trỏ GitHub thì đổi: `git remote set-url origin https://gitlab.com/hoanbucon/index-beast.git` (repo public, không cần key).
4. Tạo lệnh tắt `dc` (chạy một lần, có hiệu lực cho mọi lần đăng nhập sau). Khi quay chỉ gõ `dc ps`, `dc logs api`, tránh
   gõ lại cả dòng `docker compose -f ... -f ...` dễ sai chính tả:

   ```bash
   echo "alias dc='docker compose -f $HOME/Index-Beast/docker-compose.yml -f $HOME/Index-Beast/docker-compose.prod.yml --profile app'" >> ~/.bashrc
   source ~/.bashrc
   dc ps        # thấy danh sách container là đúng
   ```

5. Backup trước để có đường lùi (deploy.sh cũng tự backup PostgreSQL): `scripts/backup.sh daily`.
6. Terminal: chữ to (≥ 16 pt), nền tối, thu gọn prompt (`PS1='\w$ '`). Ẩn tab trình duyệt có thông tin cá nhân.

## 3. Kịch bản quay

### Cảnh 1. Mã nguồn và kiểm tra trên máy dev (~1 phút)

Máy dev, thư mục repo:

```bash
git switch main && git pull
git log --oneline -5
scripts/check-all.sh backend    # ruff, hợp đồng OpenAPI, ~1.100 unit test (khoảng 1,5 phút; có thể tua nhanh)
```

Lời thoại gợi ý: "Mã nguồn quản lý trên GitLab, nhánh `main` là bản phát hành. Mỗi lần push, hook pre-push chạy lint và test
thay cho CI."

### Cảnh 2. Vào VPS, xem hệ thống đang chạy (~1 phút)

```bash
ssh -i ~/.ssh/indexbeast-prod deploy@27.71.17.100
cd ~/Index-Beast
dc ps                       # caddy, api, bot, postgres, qdrant, redis đều healthy
docker volume ls | grep -i -E "postgres|qdrant|redis|caddy"   # dữ liệu nằm ở đây, deploy không đụng tới
```

Lời thoại: "Hệ thống gồm 6 container. Caddy là cổng duy nhất mở ra Internet (80/443, tự xin chứng chỉ HTTPS); PostgreSQL, Qdrant
và Redis chỉ nằm trong mạng Docker nội bộ."

### Cảnh 3. Tải dữ liệu từ Google Drive (mô phỏng, ~1 phút)

Dữ liệu (`data.zip`, ~17 GB: bản crawl wiki gốc và các bản chunk đã nghiệm thu) nằm trên Google Drive của nhóm, không nằm trong
repo. Lần deploy thật tải đủ file rồi giải nén đúng 4 thư mục cần để nạp; khi quay chỉ tải thử 20 giây cho thấy tốc độ:

```bash
DATA_DRIVE_ID=<id> scripts/fetch-data.sh --demo
```

`<id>` là đoạn giữa `/file/d/` và `/view` trong link chia sẻ Drive (file để chế độ "Ai có đường liên kết"). Script:

1. Lấy mã xác nhận của Google Drive (file lớn bị Drive hỏi "không quét được virus", phải gửi lại kèm mã).
2. Tải thử 20 giây, in dung lượng đã tải, xóa phần tải thử.
3. Liệt kê các thư mục sẽ giải nén và dung lượng từng thư mục, **không ghi** vào `backend/data` đang dùng. Không còn
   `~/release-data/data.zip` trên máy thì in dung lượng các thư mục đã có sẵn trong `backend/data`.

Lời thoại: "Lần deploy thật chạy `scripts/fetch-data.sh` không có `--demo`: tải đủ 17 GB (khoảng 10–30 phút) rồi chỉ giải nén
`chunk_runs/s4-wiki-release`, `chunk_runs/s5-origins-addon`, `raw` và `crawl_runs/s2-full-20261028`, khoảng 0,5 GB; ảnh minh họa
không chép lên server. Giải nén chặn đường dẫn `../` trong zip để file không ghi ra ngoài thư mục dữ liệu."

### Cảnh 4. Deploy (~3–5 phút, tua nhanh đoạn build)

```bash
scripts/deploy.sh
```

Script tự làm theo thứ tự, mỗi bước in một dòng `==>`:

1. Kiểm tra `.env`: có đủ biến, quyền 600, không còn giá trị mẫu (chỉ in tên biến, không in giá trị).
2. `git pull --ff-only` nhánh `main`.
3. Cấp quyền đọc `backend/data`, `backend/models` cho user của container api (uid 10001).
4. Backup PostgreSQL trước khi đổi (`~/indexbeast-backups/`).
5. `docker compose up -d --build`: build image api, web (Caddy chứa web tĩnh), bot; tạo lại container.
6. api khởi động chạy `alembic upgrade head` (migration), chờ tới khi `healthy`.
7. Gọi `https://<domain>/api/v1/health` qua Caddy, in `Xong: <commit cũ> -> <commit mới>` và lệnh rollback.

Không có commit mới thì bước 2 báo `Already up to date` và bước 5 dùng lại cache build: vẫn quay được, chỉ nhanh hơn.

### Cảnh 5. Nạp dữ liệu (mô phỏng, ~2 phút)

```bash
scripts/ingest-demo.sh
```

Script chạy đúng các lệnh của lần nạp thật, ở chế độ kiểm tra:

- `ingest.chunk.load_full --validate-only` cho `s4-wiki-release` (4.164 trang wiki): đọc chunk, kiểm tra provenance với bản crawl
  gốc, dừng trước khi ghi PostgreSQL (`"database_writes": 0`).
- `ingest index --dry-run` cho `s4-wiki-release` và gói bổ sung `s5-origins-addon`: đọc `chunks.jsonl`, áp chính sách nạp (ngôn
  ngữ, game scope), báo số chunk sẽ vào Qdrant, dừng trước khi tạo vector. Gói bổ sung chỉ vào Qdrant, không vào PostgreSQL
  (`load_full` chỉ nhận bản chunk đầy đủ).

Cuối cùng in số liệu thật đang phục vụ: số `documents`/`chunks` trong PostgreSQL và số điểm trong collection Qdrant.

Lời thoại: "Lần nạp thật chạy đúng hai lệnh này không có cờ kiểm tra: ghi 4.164 tài liệu, 39.574 chunk vào PostgreSQL và tạo
34.138 vector E5 trong Qdrant, mất khoảng 90 phút. Ở đây chạy chế độ kiểm tra để minh họa; dữ liệu đã nạp sẵn và được giữ qua
mọi lần deploy vì nằm trong volume."

### Cảnh 6. Kiểm tra sau deploy (~1 phút)

```bash
DOMAIN=tarnished.liemdai.io.vn
curl -fsS https://$DOMAIN/api/v1/health; echo
curl -sI https://$DOMAIN/ | grep -iE 'strict-transport|content-security|x-frame'
curl -s -o /dev/null -w '%{http_code}\n' https://$DOMAIN/api/docs     # 404: production không lộ tài liệu API
```

### Cảnh 7. Dùng thử (~2 phút)

Trình duyệt: mở `https://tarnished.liemdai.io.vn`, đăng nhập Discord hoặc Google, hỏi một câu (vd. "Malenia là ai?"), chỉ ra chữ
chạy dần (streaming) và nguồn trích dẫn. Discord: `/ask` trong kênh có bot.

### Cảnh 8 (tùy chọn). Rollback

`deploy.sh` in sẵn lệnh rollback khi xong. Chỉ quay đoạn giải thích, không cần chạy: `scripts/deploy.sh <commit-cũ>`.

## 4. Sự cố khi quay

| Hiện tượng | Xử lý |
|---|---|
| `Working tree có thay đổi chưa commit` | `git status --short` trên VPS; đừng sửa tay mã trên VPS. File lạ không cần thì `git stash -u` |
| `git pull` hỏi mật khẩu hoặc lỗi 404 | `origin` còn trỏ GitHub: xem mục 2 bước 3 |
| `setfacl` lỗi | File trong `backend/data` do container tạo (uid 10001): `docker run --rm -v "$PWD/backend/data:/d" alpine chown -R $(id -u):$(id -g) /d` rồi chạy lại |
| api không `healthy` | `dc logs --tail 100 api`; quay về bản trước bằng lệnh rollback deploy.sh in ra |
| HTTPS lỗi ngay sau deploy | DNS chưa trỏ về IP mới hoặc Caddy đang xin chứng chỉ: `dc logs --tail 50 caddy` |
| `fetch-data.sh` báo không có mã xác nhận và tải về vài KB | Link Drive chưa để "Ai có đường liên kết" hoặc sai ID; mở link bằng cửa sổ ẩn danh để thử |
| `ingest-demo.sh` báo thiếu `chunks.jsonl` | Bản chunk chưa có trên máy mới: chạy `DATA_DRIVE_ID=<id> scripts/fetch-data.sh` (tải và giải nén thật) |
