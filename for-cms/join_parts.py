r"""Nối 3 file base64 thành vnd-recognizer.zip, kiểm tra toàn vẹn, rồi giải nén.

Đặt file này cùng thư mục với:
    vnd-recognizer.zip.part1.b64.txt
    vnd-recognizer.zip.part2.b64.txt
    vnd-recognizer.zip.part3.b64.txt
rồi chạy:
    python join_parts.py                 # nối + giải nén ra thư mục vnd-recognizer\ bên cạnh
    python join_parts.py --no-extract    # chỉ tạo vnd-recognizer.zip
    python join_parts.py D:\noi_chua_cac_part --out D:\app

Chỉ dùng thư viện chuẩn của Python (3.8+), không cần cài gì thêm.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import re
import sys
import zipfile
from pathlib import Path

NAME = "vnd-recognizer.zip"
# SHA-256 của từng phần (sau khi giải base64) và của cả file zip, để phát hiện file bị lỗi khi chép / dán
PART_SHA256 = [
    "ad42f77f84b099da459faa22ce0d5c725ff849dd83bd265edf5a6aaf520d1688",
    "bad0ad2c3b4067acddabfa4e07ee3667df8ab6d6e13cb028bf2feafccdf4a4bc",
    "ab39bfa04b23e57b4c451ab5f2e9645153347163e12e84b9d3c7464fc35e4f99",
]
ZIP_SHA256 = "58029c8b71960cdc31fcb104268a61dd393ca231689fd57ed57fa72fda8330b1"


def read_part(path: Path) -> bytes:
    text = path.read_text(encoding="ascii", errors="ignore")
    text = re.sub(r"-----(BEGIN|END)[^-]*-----", "", text)  # nếu lỡ mã hoá bằng certutil -encode
    text = re.sub(r"[^A-Za-z0-9+/=]", "", text)  # bỏ xuống dòng, dấu cách khi chép / dán
    try:
        return base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as e:
        sys.exit(f"[x] {path.name}: không phải base64 hợp lệ ({e})")


def main() -> None:
    for s in (sys.stdout, sys.stderr):  # tiếng Việt không làm lỗi khi console / pipe dùng code page cũ
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?", default=str(Path(__file__).resolve().parent),
                    help="thư mục chứa 3 file part (mặc định: thư mục của script này)")
    ap.add_argument("--out", help="nơi giải nén (mặc định: cùng thư mục)")
    ap.add_argument("--no-extract", action="store_true", help="chỉ nối thành file zip, không giải nén")
    a = ap.parse_args()

    folder = Path(a.folder)
    data = b""
    for i, want in enumerate(PART_SHA256, 1):
        p = folder / f"{NAME}.part{i}.b64.txt"
        if not p.exists():
            sys.exit(f"[x] Thiếu file {p}")
        chunk = read_part(p)
        ok = hashlib.sha256(chunk).hexdigest() == want
        print(f"[{'*' if ok else 'x'}] {p.name}: {len(chunk):,} byte {'OK' if ok else '-> SAI, hãy chép lại phần này'}")
        if not ok:
            sys.exit(1)
        data += chunk

    if hashlib.sha256(data).hexdigest() != ZIP_SHA256:
        sys.exit("[x] File zip sau khi nối không khớp mã kiểm tra")
    zpath = folder / NAME
    zpath.write_bytes(data)
    print(f"[*] Đã tạo {zpath} ({len(data):,} byte)")
    if a.no_extract:
        return

    out = Path(a.out) if a.out else folder
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(out)
    app = out / "vnd-recognizer"
    print(f"[*] Đã giải nén vào {app}")
    print()
    print("Bước tiếp theo (máy cần có internet lần đầu để tải thư viện, khoảng 1 GB):")
    print(f'    cd /d "{app}"')
    print("    start.cmd          (hoặc: start.cmd cpu  nếu máy không có / không muốn dùng GPU)")


if __name__ == "__main__":
    main()
