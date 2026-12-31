"""准备本地权重，并用 llama.cpp 同时提供推理和网页服务。"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
PORT = 8103
REPO = "Qwen3-VL-2B-Instruct-GGUF"
WEIGHTS = [
    ("Qwen3VL-2B-Instruct-Q4_K_M.gguf",
     "089d75c52f4b7ffc56ba998ffc50aae89fcafc755f9e7208aacca281dca6c2ae"),
    ("mmproj-Qwen3VL-2B-Instruct-Q8_0.gguf",
     "f9a68fabba69c3b81e153367b2c7521030b0fa8bb0de400c9599c8e6725f9c82"),
]


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def prepare(name, expected):
    path = MODELS / name
    if not path.exists():
        print(f"首次下载 {name}，中断后重新运行即可续传。", flush=True)
        temp = path.with_suffix(".part")
        subprocess.run(["curl", "-fL", "--retry", "4", "-C", "-", "-o", str(temp),
                        f"https://huggingface.co/Qwen/{REPO}/resolve/main/{name}"], check=True)
        if checksum(temp) != expected:
            raise SystemExit(f"权重校验失败，请移走 {temp} 后重试。")
        temp.rename(path)
    elif checksum(path) != expected:
        raise SystemExit(f"本地权重不完整或版本不符，请检查 {path}。")
    return str(path)


def main():
    parser = argparse.ArgumentParser(description=REPO)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--cpu", action="store_true", help="关闭 GPU 加速")
    parser.add_argument("--prepare", action="store_true", help="仅准备和校验权重")
    args = parser.parse_args()
    MODELS.mkdir(exist_ok=True)
    files = [prepare(name, digest) for name, digest in WEIGHTS]
    if args.prepare:
        print("权重校验通过")
        return
    local = ROOT.parent / ".llama" / "llama-server"
    server = str(local) if local.is_file() else shutil.which("llama-server")
    if not server:
        raise SystemExit("未找到 llama-server，请按 README.md 安装 llama.cpp。")
    cmd = [server, "-m", files[0], "--offline", "--host", "127.0.0.1",
           "--port", str(args.port), "--path", str(ROOT / "web"),
           "--cors-origins", f"http://127.0.0.1:{args.port}",
           "--parallel", "1", "--ctx-size", "8192"]
    if len(files) == 2:
        cmd.extend(["--mmproj", files[1]])
    if args.cpu:
        cmd.extend(["-ngl", "0", "--no-mmproj-offload"])
    print(f"模型加载完成后访问 http://127.0.0.1:{args.port}/ ，按 Ctrl+C 停止。", flush=True)
    os.execv(server, cmd)


if __name__ == "__main__":
    main()
