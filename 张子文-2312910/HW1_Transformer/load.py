"""按评论主题划分训练集和测试集，避免相同句子同时出现。"""
import torch
from torch.utils.data import DataLoader, TensorDataset

LABELS = ("负面", "正面")
WORDS = ("糟糕 难看 无聊 失望 难听 讨厌 差劲 难用", "精彩 好看 有趣 满意 动听 喜欢 优秀 好用")
MAX_LEN = 48


def reviews(subjects):
    for subject in subjects:
        for polarity, words in enumerate(WORDS):
            for word in words.split():
                for pattern in ("{}", "很{}", "真的{}", "非常{}", "实在{}", "太{}了"):
                    yield subject + pattern.format(word), polarity
                for pattern in ("不{}", "并不{}", "一点也不{}"):
                    yield subject + pattern.format(word), 1 - polarity


def encode(text, vocab):
    # 最后一个有效位置放分类标记，因果注意力可在此读取整个句子。
    ids = [vocab.get(ch, 1) for ch in text.strip()[:MAX_LEN - 1]] + [2]
    return ids + [0] * (MAX_LEN - len(ids))


def data():
    train = list(reviews(["这部电影", "这个作品", "整体感觉", "我觉得", "这个产品", "这首歌"]))
    test = list(reviews(["这部剧", "这个游戏"]))
    vocab = {ch: i for i, ch in enumerate(sorted(set("".join(s for s, _ in train))), 3)}

    def batches(rows, shuffle):
        x = torch.tensor([encode(s, vocab) for s, _ in rows])
        y = torch.tensor([label for _, label in rows])
        return DataLoader(TensorDataset(x, y), batch_size=64, shuffle=shuffle)

    return vocab, batches(train, True), batches(test, False)
