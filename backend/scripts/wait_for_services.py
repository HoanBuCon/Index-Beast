"""Chờ các service mạng mở cổng TCP trước khi chạy integration tests trong CI.
GitLab khởi động service song song với job nên chúng có thể chưa sẵn sàng.

Dùng: python -m scripts.wait_for_services postgres:5432 redis:6379 qdrant:6333 [--timeout 60]
Thoát 0 khi mọi cổng đã mở, 1 khi hết thời gian (in ra cổng còn đóng).

Phụ trách: TV1 · [S5] CI trên GitLab
"""

import argparse
import socket
import sys
import time


def parse_target(value: str) -> tuple[str, int]:
    host, sep, port = value.rpartition(":")
    if not sep or not host or not port.isdigit() or not 0 < int(port) < 65536:
        raise argparse.ArgumentTypeError(f"cần dạng host:port, nhận {value!r}")
    return host, int(port)


def is_open(host: str, port: int, timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def wait(
    targets: list[tuple[str, int]],
    timeout: float,
    interval: float = 1.0,
    check=is_open,
    clock=time.monotonic,
    sleep=time.sleep,
) -> list[tuple[str, int]]:
    """Trả về các cổng vẫn đóng khi hết thời gian (rỗng = tất cả đã mở)."""
    deadline = clock() + timeout
    pending = list(targets)
    while True:
        pending = [t for t in pending if not check(*t)]
        if not pending or clock() >= deadline:
            return pending
        sleep(interval)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("targets", nargs="+", type=parse_target)
    parser.add_argument("--timeout", type=float, default=60)
    args = parser.parse_args(argv)
    closed = wait(args.targets, args.timeout)
    for host, port in closed:
        print(f"chưa mở: {host}:{port}", file=sys.stderr)
    return 1 if closed else 0


if __name__ == "__main__":
    sys.exit(main())
