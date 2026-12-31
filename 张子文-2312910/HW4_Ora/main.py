"""离线课堂演示。只启动本机 llama.cpp，不启动 Ora 真机服务。"""
import argparse
import os
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent
DEFAULT = ROOT.parent / "HW2_LLM/models/qwen2.5-1.5b-instruct-q4_k_m.gguf"


def main():
    parser = argparse.ArgumentParser(description="Ora 双臂仿真智能体")
    parser.add_argument("--model", type=Path, default=DEFAULT, help="已有本地 GGUF 指令模型")
    parser.add_argument("--port", type=int, default=8104)
    args = parser.parse_args()
    if not args.model.is_file():
        parser.error("找不到已有权重，请用 --model 指定本机 GGUF 文件。程序不下载权重。")
    server = ROOT.parent / ".llama/llama-server"
    if not server.is_file():
        server = shutil.which("llama-server")
    if not server:
        parser.error("需要本机已安装的 llama-server")
    url = f"http://127.0.0.1:{args.port}"
    print(f"加载后打开 {url}/  ·  Ctrl+C 停止", flush=True)
    os.execv(server, [str(server), "--offline", "-m", str(args.model.resolve()),
                      "--host", "127.0.0.1", "--port", str(args.port),
                      "--cors-origins", url, "--path", str(ROOT / "web"),
                      "--parallel", "1", "--ctx-size", "4096"])


if __name__ == "__main__":
    main()
