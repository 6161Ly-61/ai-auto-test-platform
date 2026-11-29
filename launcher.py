"""一键启动器：启动平台服务，并在服务就绪后自动打开浏览器。

双击「一键启动.bat」即可；也可在命令行执行：
    .venv\\Scripts\\python.exe launcher.py
"""
import os
import socket
import sys
import threading
import time
import webbrowser

import uvicorn

HOST = "127.0.0.1"
PORT = int(os.environ.get("ATP_PORT", "8000"))
URL = f"http://{HOST}:{PORT}/"


def port_in_use() -> bool:
    try:
        with socket.create_connection((HOST, PORT), timeout=0.5):
            return True
    except OSError:
        return False


def open_browser_when_ready() -> None:
    for _ in range(120):  # 最多等 60 秒
        try:
            with socket.create_connection((HOST, PORT), timeout=0.5):
                webbrowser.open(URL)
                return
        except OSError:
            time.sleep(0.5)


def main() -> int:
    if port_in_use():
        print(f"检测到平台已经在运行，直接打开网页：{URL}")
        webbrowser.open(URL)
        return 0

    print("=" * 56)
    print("  AI 自动化测试平台 正在启动…")
    print(f"  启动后浏览器会自动打开：{URL}")
    print("  关闭本窗口即可停止平台（或按 Ctrl+C）")
    print("=" * 56)

    threading.Thread(target=open_browser_when_ready, daemon=True).start()
    try:
        uvicorn.run("app.main:app", host=HOST, port=PORT, reload=False, log_level="info")
    except KeyboardInterrupt:
        pass
    except Exception as exc:  # 端口占用等异常给出可读提示
        print(f"\n启动失败：{exc}")
        print("如果提示端口被占用，请先关闭已运行的平台窗口再试。")
        input("按回车键退出…")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
