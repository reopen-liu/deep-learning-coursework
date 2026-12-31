"""Decoder-only Transformer，手写多头因果注意力和残差块。"""
import torch
from torch import nn
from load import MAX_LEN


class CausalAttention(nn.Module):
    def __init__(self, width, heads):
        super().__init__()
        assert width % heads == 0
        self.heads = heads
        self.dim = width // heads
        self.qkv = nn.Linear(width, 3 * width)
        self.out = nn.Linear(width, width)
        self.register_buffer("future", torch.ones(MAX_LEN, MAX_LEN, dtype=torch.bool).triu(1))

    def forward(self, x, padding):
        b, t, d = x.shape
        q, k, v = self.qkv(x).reshape(b, t, 3, self.heads, self.dim).permute(2, 0, 3, 1, 4)
        scores = (q @ k.transpose(-1, -2)) / self.dim ** 0.5
        mask = self.future[:t, :t] | padding[:, None, None, :]
        weights = scores.masked_fill(mask, float("-inf")).softmax(-1)
        return self.out((weights @ v).transpose(1, 2).reshape(b, t, d))


class Block(nn.Module):
    def __init__(self, width, heads):
        super().__init__()
        self.norm1 = nn.LayerNorm(width)
        self.attention = CausalAttention(width, heads)
        self.norm2 = nn.LayerNorm(width)
        self.ffn = nn.Sequential(nn.Linear(width, 4 * width), nn.GELU(), nn.Linear(4 * width, width))

    def forward(self, x, padding):
        x = x + self.attention(self.norm1(x), padding)
        return x + self.ffn(self.norm2(x))


class Transformer(nn.Module):
    def __init__(self, size, width=48, heads=4, layers=2):
        super().__init__()
        self.token = nn.Embedding(size, width, padding_idx=0)
        self.position = nn.Embedding(MAX_LEN, width)
        self.blocks = nn.ModuleList(Block(width, heads) for _ in range(layers))
        self.classifier = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, 2))

    def forward(self, ids):
        lengths = ids.ne(0).sum(1)
        ids = ids[:, :lengths.max()]
        x = self.token(ids) + self.position(torch.arange(ids.size(1)))
        for block in self.blocks:
            x = block(x, ids.eq(0))
        return self.classifier(x[torch.arange(len(ids)), lengths - 1])
