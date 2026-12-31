"""macOS 单作业入口。共享 Ollama 独立运行，关闭一个窗口不影响其他作业。"""

import argparse
import fcntl
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from http.client import HTTPConnection, HTTPException
from pathlib import Path

from model import MODEL

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".runtime"


def get_json(port, path):
    conn = HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        if response.status == 200:
            data = json.loads(response.read())
            if isinstance(data, dict):
                return data
    except (OSError, HTTPException, ValueError):
        pass
    finally:
        conn.close()
    return {}


def available(port):
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def ensure_model():
    runner = RUNTIME / "ollama"
    env = dict(os.environ, OLLAMA_HOST="127.0.0.1:11434", OLLAMA_NO_CLOUD="1")
    if runner.is_file():
        env["OLLAMA_MODELS"] = str(RUNTIME / "models")
    else:
        runner = shutil.which("ollama")
    tags = get_json(11434, "/api/tags")
    if "models" not in tags:
        if not runner:
            sys.exit("请先安装 Ollama。")
        if not available(11434):
            sys.exit("11434 端口已占用，请检查 Ollama 状态。")
        with (RUNTIME / "ollama.log").open("ab") as log:
            server = subprocess.Popen(
                [runner, "serve"],
                env=env,
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
            )
        for _ in range(60):
            time.sleep(0.5)
            tags = get_json(11434, "/api/tags")
            if "models" in tags or server.poll() is not None:
                break
        if "models" not in tags:
            sys.exit("Ollama 启动失败，请查看 .runtime/ollama.log")
    if not any(item.get("name") == MODEL for item in tags["models"]):
        if not runner:
            sys.exit(f"请在本机 Ollama 中安装 {MODEL}")
        subprocess.run([runner, "pull", MODEL], env=env, check=True)


def launch(number):
    port = 8000 + number
    url = f"http://127.0.0.1:{port}"
    RUNTIME.mkdir(exist_ok=True)
    # 仅在启动阶段加锁，防止同时双击时重复启动服务或下载权重。
    with (RUNTIME / "launch.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        existing = not available(port)
        if existing:
            info = get_json(port, "/info")
            if info.get("number") != number or info.get("model") != MODEL:
                sys.exit(f"端口 {port} 已被占用，未启动 HW{number}。")
        ensure_model()
        if existing:
            print(f"HW{number} 已在运行  {url}，可关闭此窗口。")
            return
        app = subprocess.Popen([sys.executable, str(ROOT / f"HW{number}/app.py")])
        try:
            for _ in range(80):
                if app.poll() is not None:
                    sys.exit(f"HW{number} 启动失败，请检查上方日志。")
                info = get_json(port, "/info")
                if info.get("number") == number and info.get("ready"):
                    break
                time.sleep(0.25)
            else:
                sys.exit(f"HW{number} 未就绪，请检查模型和端口 {port}。")
        except BaseException:
            app.terminate()
            app.wait()
            raise

    print(f"HW{number} 已就绪  {url}\n按 Ctrl+C 仅停止 HW{number}。", flush=True)
    try:
        sys.exit(app.wait())
    finally:
        if app.poll() is None:
            app.terminate()
            app.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("number", type=int, choices=(2, 3, 4))
    try:
        launch(parser.parse_args().number)
    except KeyboardInterrupt:
        pass
