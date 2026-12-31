# HW1 · 手写 Transformer 的 IMDB 情感分类

将英文影评分为正面或负面。分类模型由 PyTorch 张量运算与基础层构成，无需 Ollama。训练和预测使用[手写多头注意力](code/model.py)，仅[对照测试](code/model.py#L171-L186)调用 PyTorch 的 MultiheadAttention。

## 代码结构

代码只有五个文件：

| 文件 | 内容 |
| --- | --- |
| [config.py](code/config.py) | 超参数与默认权重路径 |
| [data.py](code/data.py) | 分词、词表与 DataLoader |
| [model.py](code/model.py) | 手写多头注意力、编码器、解码器与 `check_attention()` 对照测试 |
| [train.py](code/train.py) | `train()`、`main()` 入口，并以 `--test` 转调测试 |
| [load.py](code/load.py) | `load_model()` 载入权重、`test()` 在测试集上评估 |

## 运行

使用 Python 3.12，在激活的虚拟环境中从个人作业目录（刘怀宇-2311311）执行以下命令。首次训练会下载 [IMDB](https://huggingface.co/datasets/stanfordnlp/imdb) 数据集。测试时也需访问数据集，用训练集按相同排序重建词表。

```bash
python -m pip install -r HW1/requirements.txt
cd HW1/code
python model.py
python train.py --output run42.pt
python load.py --weights run42.pt
```

`python model.py` 运行注意力对照测试；`python train.py --test --weights run42.pt` 与 `python load.py --weights run42.pt` 等效。

默认权重为 `code/sentiment_model.pt`，随仓库提供，可直接运行 `python load.py` 评估（见下方 74.16% 的兼容性验证）。训练会拒绝覆盖已有权重，重复实验请用 `--output` 指定新路径。

## 从词元到类别

```mermaid
flowchart LR
    A[影评] --> B[小写分词与定长编码]
    B --> C[词嵌入与可学习位置向量]
    C --> D[编码器自注意力与前馈层]
    Q[一个可学习查询] --> E[解码器自注意力]
    D -->|K 和 V| F[交叉注意力]
    E -->|Q| F
    F --> G[分类层输出两个分数]
```

[预处理](code/data.py) 从训练集构建词表，保留前 64 个词，短句补零。[网络](code/model.py) 将 56 维表示拆成 8 个头，每头 7 维。对每个头计算 `softmax(QKᵀ / √7) V`，各头拼接后线性投影。编码器每头分数矩阵形状为 64 × 64，交叉注意力为 1 × 64。分类查询长度为 1，它的自注意力权重恒为 1，跨词汇总由交叉注意力完成。

[对照测试](code/model.py#L171-L186) 用相同参数比较三种序列形状，逐一核对前向输出、平均注意力权重和各参数梯度。Q、K、V 参数沿用原权重的打包顺序，便于独立检查实现替换的影响。

## 本机实验结果

在 CPU 上使用 Python 3.12、PyTorch 2.14.1 和 datasets 5.0.1。训练集和测试集各 25,000 条。手动种子 42，Adam 学习率 0.001，批大小 64，交叉熵损失，5 轮。训练指标按该轮各批次的样本数加权。

| 轮次 | 训练损失 | 训练准确率 |
| ---: | ---: | ---: |
| 1 | 0.6260 | 62.86% |
| 2 | 0.4899 | 76.09% |
| 3 | 0.3859 | 82.94% |
| 4 | 0.2958 | 87.75% |
| 5 | 0.2035 | 92.42% |

- 新训练的权重在测试集上达到 **73.61%**。最后一轮训练准确率与测试准确率相差 18.81 个百分点，有过拟合迹象。更严格的模型选择可以从训练集独立划出验证集，依据验证损失早停。
- 另用原有本地权重验证兼容性，替换注意力前后测试准确率均为 **74.16%**。这组旧权重与上表的训练过程相互独立。
- 为复现原网络行为，本实验未屏蔽补齐位置，较长的影评也会损失后半段信息。后续可加入 padding mask 并对比不同截断长度。
