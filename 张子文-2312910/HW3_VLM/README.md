# 作业三 · 本地 Qwen 图片问答

在本目录运行 `python3 main.py`，待模型加载完成后访问 <http://127.0.0.1:8103/>。按 Ctrl+C 停止。可加 `--cpu` 使用纯 CPU，或用 `--port 8203` 更换端口。

## 运行环境

- Python 3.9 以上，启动器只使用标准库。首次下载需要 curl。
- 从 [llama.cpp b13710 发布页](https://github.com/ggml-org/llama.cpp/releases/tag/b13710) 下载对应平台的完整包，将包含 llama-server 的目录加入 PATH，或解压到作业目录上一级的 `.llama`。
- [Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF) 使用 Q4_K_M 语言模型和 Q8_0 视觉投影文件，共约 1.55 GB。用 `python3 main.py --prepare` 可提前下载并校验两个文件。权重保存在 models 目录，后续启动无需联网。

## 演示步骤

1. 点击“试用示例图表”，再点击“提问”。图中 2 月最高（50 本），3 月最低（20 本），相差 30 本。可据此检查回答。
2. 保留图表，换一个问题，例如“按月份列出借书量”，检查各月数值（30、50、20、40）。
3. 上传本地照片，选择“描述画面中的主要内容”，点击“提问”。也可上传文字截图测试识别效果。

## 实现

main.py 校验 SHA-256，启动只监听回环地址的 llama-server，通过 --mmproj 加载视觉模块。web/vision.js 在浏览器内预览图片，按比例将长边限制在 1280 像素，再把图片与问题一起发到本机 /v1/chat/completions。每次请求独立，只包含当前图片和当前问题。支持不超过 10 MB 的 JPEG、PNG、WebP。小字、计数和计算可能出错，请对照原图核实。
