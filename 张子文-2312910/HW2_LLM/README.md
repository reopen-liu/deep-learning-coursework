# 作业二 · 本地 Qwen 聊天窗口

在本目录下运行 `python3 main.py`，待模型加载完成后访问 <http://127.0.0.1:8102/>。在终端按 Ctrl+C 停止。默认使用本机可用的加速设备，纯 CPU 演示可运行 `python3 main.py --cpu`。

## 运行环境

- Python 3.9 以上，启动器只使用标准库。首次下载需要 curl。
- 从 [llama.cpp b13710 发布页](https://github.com/ggml-org/llama.cpp/releases/tag/b13710) 下载对应平台的完整包，将包含 llama-server 的目录加入 PATH，或解压到作业目录上一级的 `.llama`。
- 使用 [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) 的 Q4_K_M 量化权重，约 1.12 GB。可用 `python3 main.py --prepare` 提前下载并校验。权重位于 models 目录，后续启动无需联网。
- 若端口被占用，使用 `python3 main.py --port 8202` 并访问对应端口。

## 演示步骤

1. 输入“请记住我的代号是松树”，观察文字逐步显示。
2. 追问“我的代号是什么？”，验证模型是否利用上文。
3. 点击“新对话”，输入新问题，验证聊天记录已清空。

## 实现

main.py 校验 SHA-256 后启动本地 llama-server，只监听回环地址。web/chat.js 将最近三轮问答与当前消息一起发到同源的 /v1/chat/completions，并解析 SSE 流。消息保存在当前页面内存中。上下文长度为 8192 tokens，单次最多生成 512 tokens。若长消息超出窗口，可缩短输入或新建对话。
