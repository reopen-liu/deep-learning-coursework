# 深度学习课程作业

从用张量运算实现多头注意力，到让一个本地多模态模型阅读资料、选择工具并引用原文。四份作业都可以单独运行。HW2–HW4 共享 **Qwen3.5-4B**，用同一个 Ollama 服务完成对话、读图、文字识别和工具调用。

| 作业 | 可以验证什么 | 入口 |
| --- | --- | --- |
| [HW1 · 影评情感分类](HW1/) | 手写多头注意力，与 PyTorch 对照输出和梯度 | [注意力实现](HW1/code/model.py) |
| [HW2 · LocalChat](HW2/) | 多轮对话、流式输出、停止生成、历史会话 | [本地 8002](http://127.0.0.1:8002) |
| [HW3 · VisionChat](HW3/) | 图片描述、读图、文字提取和连续追问 | [本地 8003](http://127.0.0.1:8003) |
| [HW4 · StudyAgent](HW4/) | 读取课件、检索原文、调用计算器并导出学习报告 | [本地 8004](http://127.0.0.1:8004) |

## 快速运行

推荐 Python 3.12。以下命令在个人作业目录（刘怀宇-2311311）执行。仅做 HW1 可直接看[训练说明](HW1/README.md)，无需安装 Ollama。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

安装 [Ollama](https://ollama.com/download)，启动桌面应用或在独立终端运行 `ollama serve`。首次下载 [qwen3.5:4b](https://ollama.com/library/qwen3.5:4b) 约需 3.32 GB，包含图像投影组件。首次安装需联网，完成后应用只访问回环地址，无需 API 密钥。

```bash
ollama pull qwen3.5:4b
ollama list
```

选择一个入口，浏览器打开表格中的对应地址。并行运行时每条命令使用单独的终端。

```bash
python HW2/app.py
python HW3/app.py
python HW4/app.py
```

macOS 可在对应目录中双击 [HW2/start.command](HW2/start.command)、[HW3/start.command](HW3/start.command) 或 [HW4/start.command](HW4/start.command)。每个窗口只负责一份作业，重复启动会复用已有服务。按 Ctrl+C 停止该窗口启动的应用，其他作业和共用的 Ollama 继续运行。

启动脚本优先复用已启动的本机 Ollama，否则使用项目内的 `.runtime/ollama` 或系统 PATH 中的 ollama。缺少模型时会尝试下载。三个文件夹都需要保留个人作业目录（刘怀宇-2311311）的 shared 和 .venv。

## 代码结构

```mermaid
flowchart LR
    Chat[HW2 对话历史] --> API[shared/model.py]
    Vision[HW3 图片与问题] --> API
    Agent[HW4 资料与工具] --> API
    API -->|127.0.0.1:11434| Q[Ollama · Qwen3.5-4B]
    Q -->|工具请求| Agent
```

- 每个应用的 `app.py` 定义端口，`task.py` 实现任务。共享的 [FastAPI 服务](shared/server.py) 提供流式响应和错误提示，[前端](shared/web/) 使用原生 HTML、CSS 和 JavaScript。
- HW2 将最近 25 个会话保存在当前浏览器的本地存储中。HW3 和 HW4 在请求中处理上传文件，应用不建立持久文件库。仅在自己的电脑上运行，上传可信的课程资料。
- Git 忽略虚拟环境、运行缓存和新训练产生的权重文件；HW1 的默认权重 `sentiment_model.pt` 随仓库提供。HW1 的分类器独立训练，HW2–HW4 不需要额外的向量模型或 OCR 模型。

## 测试

```bash
# 无需模型，覆盖解析、检索、计算、工具循环、导出与流式接口
python -m unittest discover -s tests -v

# 三个服务都已启动时，用实际模型验证记忆、读图、计算和跨文档回答
python tests/live.py
```

真实推理测试会检查关键数字和工具调用。生成文本随版本和硬件而变化，断言失败时请对照终端输出与示例原文。各作业目录包含复现实例和结果。
