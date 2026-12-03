#!/usr/bin/env bash
# Tải data.zip (backend/data thô, ~17 GB, TV2 duyệt) từ Google Drive về VPS rồi giải nén ĐÚNG các thư mục cần để nạp:
#   data/chunk_runs/s4-wiki-release, data/chunk_runs/s5-origins-addon   chunk đã nghiệm thu (nạp PostgreSQL + Qdrant)
#   data/raw, data/crawl_runs/s2-full-20261028                          bản crawl gốc, load_full cần để kiểm provenance
# Không giải nén ảnh và các bản chunk cũ. Sau bước này: scripts/deploy.sh rồi nạp dữ liệu (docs/demo-deploy.md).
#
#   DATA_DRIVE_ID=<id> scripts/fetch-data.sh          tải đủ (~17 GB, chạy nền được bằng nohup) rồi giải nén
#   DATA_DRIVE_ID=<id> scripts/fetch-data.sh --demo   quay video: tải thử 20 giây để thấy tốc độ, xóa phần đã tải;
#                                                     giải nén ở chế độ liệt kê, không ghi đè dữ liệu đang dùng
# <id> là đoạn giữa /file/d/ và /view trong link chia sẻ Drive. File phải ở chế độ "Ai có đường liên kết".
# Biến tùy chọn: DATA_DIR (mặc định ~/release-data, nơi giữ data.zip; ngoài repo), DEMO_SECONDS (mặc định 20).
# Phụ trách: TV1 · [S6] Video mô phỏng deploy
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=$PWD

DEMO=0
[ "${1:-}" = --demo ] && DEMO=1
ID=${DATA_DRIVE_ID:?Đặt DATA_DRIVE_ID=<id file Google Drive>}
DATA_DIR=${DATA_DIR:-$HOME/release-data}
URL="https://drive.usercontent.google.com/download?id=$ID&export=download"
WANT="data/chunk_runs/s4-wiki-release/ data/chunk_runs/s5-origins-addon/ data/raw/ data/crawl_runs/s2-full-20261028/"

step() { printf '\n==> %s\n' "$*"; }
die() { echo "LỖI: $*" >&2; exit 1; }

mkdir -p "$DATA_DIR" && chmod 700 "$DATA_DIR"

# File lớn: Drive trả trang "không quét được virus" kèm uuid xác nhận thay vì file; gửi lại kèm confirm + uuid
step "Lấy mã xác nhận tải của Google Drive"
uuid=$(curl -sL "$URL" | grep -oE 'name="uuid" value="[^"]+"' | cut -d'"' -f4 || true)
[ -n "$uuid" ] && echo "    có mã xác nhận" || echo "    không cần mã xác nhận (file nhỏ) hoặc link chưa công khai"
DL="$URL&confirm=t&uuid=$uuid"

if [ "$DEMO" = 1 ]; then
  step "Tải thử ${DEMO_SECONDS:-20} giây (bản đầy đủ ~17 GB)"
  part="$DATA_DIR/data.zip.demo"
  curl -L --progress-bar --max-time "${DEMO_SECONDS:-20}" -o "$part" "$DL" || true   # hết giờ: curl thoát 28, bình thường
  echo "    đã tải $(du -h "$part" | cut -f1) trong ${DEMO_SECONDS:-20} giây; xóa phần tải thử"
  rm -f "$part"
else
  step "Tải data.zip vào $DATA_DIR (có thể mất 10–30 phút)"
  curl -L --retry 5 --progress-bar -o "$DATA_DIR/data.zip.part" "$DL"
  mv "$DATA_DIR/data.zip.part" "$DATA_DIR/data.zip"
fi

ZIP="$DATA_DIR/data.zip"
if [ ! -f "$ZIP" ]; then
  [ "$DEMO" = 1 ] || die "Không thấy $ZIP"
  step "Dữ liệu đang dùng (không có data.zip trên máy này để liệt kê)"
  du -sh backend/data/chunk_runs/s4-wiki-release backend/data/chunk_runs/s5-origins-addon \
    backend/data/raw backend/data/crawl_runs/s2-full-20261028 2>&1 || true
  exit 0
fi

step "Giải nén các thư mục cần $([ "$DEMO" = 1 ] && echo '(chỉ liệt kê, không ghi)')"
# python3 có sẵn trên Ubuntu, không cần cài unzip. Chặn đường dẫn ../ hoặc tuyệt đối trong zip (zip slip).
python3 - "$ZIP" "$REPO/backend" "$DEMO" $WANT <<'PY'
import collections, sys, zipfile

zip_path, dest, demo, *want = sys.argv[1:]
with zipfile.ZipFile(zip_path) as z:
    names = [n for n in z.namelist() if n.startswith(tuple(want)) and not n.endswith(".py")]
    if not names:
        sys.exit("zip không có thư mục cần (sai file?)")
    if any(".." in n.split("/") or n.startswith("/") for n in names):
        sys.exit("zip có đường dẫn không an toàn, dừng")
    sizes = collections.Counter()
    for info in z.infolist():
        if info.filename in names:
            sizes[next(w for w in want if info.filename.startswith(w))] += info.file_size
    for w in want:
        print(f"    {w:42} {sizes[w] / 2**20:8.1f} MB")
    if demo == "1":
        print(f"    {len(names)} file sẽ được giải nén vào {dest}/data (chế độ demo: không ghi)")
    else:
        z.extractall(dest, names)
        print(f"    đã giải nén {len(names)} file vào {dest}/data")
PY
