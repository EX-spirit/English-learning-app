#!/usr/bin/env python3
"""Start TestWeave on localhost and open the default browser."""

from __future__ import annotations

import argparse
import functools
import http.server
import threading
import errno
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path


APP_DIR = Path(__file__).resolve().parent


class AppRequestHandler(http.server.SimpleHTTPRequestHandler):
    def _deny_private_files(self) -> bool:
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        hidden_parts = [part for part in path.split("/") if part.startswith(".") and part not in {".well-known"}]
        if hidden_parts:
            self.send_error(404, "Not found")
            return True
        return False

    def do_GET(self) -> None:
        if not self._deny_private_files():
            super().do_GET()

    def do_HEAD(self) -> None:
        if not self._deny_private_files():
            super().do_HEAD()

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Permitted-Cross-Domain-Policies", "none")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=(), usb=()")
        super().end_headers()


def existing_url(host: str, port: int) -> str | None:
    check_host = "127.0.0.1" if host in {"0.0.0.0", "::"} else host
    url = f"http://{check_host}:{port}/"
    try:
        with urllib.request.urlopen(url, timeout=1.2) as response:
            content = response.read(16384).decode("utf-8", errors="ignore")
    except Exception:
        return None
    return url if "TestWeave" in content else None


def main() -> None:
    parser = argparse.ArgumentParser(description="启动 TestWeave 智测知识平台")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    existing = existing_url(args.host, args.port)
    if existing:
        print(f"TestWeave 已在运行：{existing}")
        if not args.no_browser:
            webbrowser.open(existing, new=2)
        return

    handler = functools.partial(AppRequestHandler, directory=str(APP_DIR))
    try:
        server = http.server.ThreadingHTTPServer((args.host, args.port), handler)
    except OSError as error:
        address_in_use = error.errno in {errno.EADDRINUSE, getattr(errno, "WSAEADDRINUSE", -1)}
        address_in_use = address_in_use or getattr(error, "winerror", None) in {10013, 10048}
        if address_in_use:
            raise SystemExit(
                f"端口 {args.port} 已被其他程序占用。为避免切换网址后 IndexedDB 看起来全部消失，"
                "启动器不会自动更换端口。请关闭占用该端口的程序，或明确使用 --port 指定新端口；"
                "换端口会使用另一份浏览器存储。"
            ) from error
        raise
    port = server.server_port
    browser_host = "127.0.0.1" if args.host in {"0.0.0.0", "::"} else args.host
    url = f"http://{browser_host}:{port}/"
    print("=" * 62)
    print(" TestWeave 智测知识平台已启动")
    print(f" 浏览器地址：{url}")
    print(" 关闭窗口或按 Ctrl+C 可停止服务")
    print(" 请始终使用同一个网址；换端口或 localhost/127.0.0.1 会切换浏览器存储。")
    print("=" * 62)
    if not args.no_browser:
        timer = threading.Timer(0.8, lambda: webbrowser.open(url, new=2))
        timer.daemon = True
        timer.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nTestWeave 已停止。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
