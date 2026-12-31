# 张子文 · 深度学习课程个人作业

学号 2312910。每次作业目录内有独立的运行与演示说明。

| 作业 | 所用模型 | 权重准备 |
| --- | --- | --- |
| [HW1 · 中文短评情感分类](HW1_Transformer/) | 手写 Decoder-only Transformer，2 层 Decoder，4 个注意力头，隐藏维度 48 | 在 CPU 上运行 `python main.py --epochs 15` 生成 `sentiment.pt` |
| [HW2 · 本地多轮聊天](HW2_LLM/) | [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)，GGUF Q4_K_M | 启动器可下载并校验 |
| [HW3 · 本地图片问答](HW3_VLM/) | [Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF)，GGUF Q4_K_M，搭配 Q8_0 视觉投影 | 启动器可下载并校验两份文件 |
| [HW4 · Ora 双臂仿真智能体](HW4_Ora/) | 复用 HW2 的 Qwen2.5-1.5B-Instruct 选择预设动作，使用 Ora 的 YAM 运动学模拟运动 | 先准备 HW2 权重，或传入已有 GGUF 路径 |

## 快速运行

HW1 依赖 PyTorch。HW2、HW3、HW4 使用 Python 3.9 以上和本机 llama.cpp b13710。安装方式、模型文件名与示例见各作业说明。分别从个人作业目录运行：

```sh
python3 HW2_LLM/main.py  # http://127.0.0.1:8102/
python3 HW3_VLM/main.py  # http://127.0.0.1:8103/
python3 HW4_Ora/main.py  # http://127.0.0.1:8104/
```

三个服务各占用一个终端。权重保存在本机，推理通过本机回环地址完成。
