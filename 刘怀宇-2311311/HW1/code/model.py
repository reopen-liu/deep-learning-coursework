"""手写多头注意力与 IMDB 情感分类网络。"""

import math

import torch
from torch import nn
from torch.nn import functional as F

from config import HIDDEN_UNITS, INPUT_UNITS, NUM_CLASSES, NUM_HEADS, TIME_STEPS


class MultiHeadAttention(nn.Module):
    """输出批量优先的无掩码多头注意力。"""

    def __init__(self, embed_dim, num_heads):
        super().__init__()
        if embed_dim % num_heads:
            raise ValueError("嵌入维度必须能被头数整除")
        self.heads = num_heads
        self.width = embed_dim // num_heads
        # 与 PyTorch 保持同样的打包顺序，以便直接读取旧模型。
        self.in_proj_weight = nn.Parameter(torch.empty(3 * embed_dim, embed_dim))
        self.in_proj_bias = nn.Parameter(torch.zeros(3 * embed_dim))
        nn.init.xavier_uniform_(self.in_proj_weight)
        self.out_proj = nn.Linear(embed_dim, embed_dim)
        nn.init.zeros_(self.out_proj.bias)

    def forward(self, query, key, value):
        batch, length, dim = query.shape
        heads = []
        for x, w, b in zip(
            (query, key, value),
            self.in_proj_weight.chunk(3),
            self.in_proj_bias.chunk(3),
        ):
            projected = F.linear(x, w, b)
            heads.append(
                projected.view(batch, -1, self.heads, self.width).transpose(1, 2)
            )
        q, k, v = heads
        scores = (q @ k.transpose(-1, -2)) / math.sqrt(self.width)
        weights = scores.softmax(dim=-1)
        context = (weights @ v).transpose(1, 2).reshape(batch, length, dim)
        return self.out_proj(context), weights.mean(dim=1)


class Transformer_Encoder(nn.Module):
    def __init__(self, vocab_size, input_units, time_steps, num_heads):
        super().__init__()

        self.emb = nn.Embedding(vocab_size, input_units)

        self.pos_emb = nn.Parameter(torch.randn(1, time_steps, input_units))

        self.m_attn = MultiHeadAttention(
            embed_dim=input_units,
            num_heads=num_heads,
        )

        self.ln = nn.LayerNorm(input_units)

        self.l1 = nn.Linear(input_units, input_units)

        self.relu = nn.ReLU()

    def forward(self, input_tensor):
        input_tensor = self.emb(input_tensor)

        input_tensor += self.pos_emb

        out_att = self.m_attn(input_tensor, input_tensor, input_tensor)

        out = self.ln(out_att[0] + input_tensor)

        out_l1 = self.l1(out)

        out_l1 = self.relu(out_l1)

        out = self.ln(out + out_l1)

        return out


class Transformer_Decoder(nn.Module):
    def __init__(self, input_units, num_heads, hidden_units, num_classes):
        super().__init__()

        self.query = nn.Parameter(torch.randn(1, 1, input_units))

        self.m_attn = MultiHeadAttention(
            embed_dim=input_units,
            num_heads=num_heads,
        )

        self.cross_attn = MultiHeadAttention(
            embed_dim=input_units,
            num_heads=num_heads,
        )

        self.ln = nn.LayerNorm(input_units)

        self.l1 = nn.Linear(input_units, input_units)

        self.relu = nn.ReLU()

        self.l2 = nn.Linear(input_units, hidden_units)

        self.l3 = nn.Linear(hidden_units, num_classes)

    def forward(self, memory):
        query = self.query.expand(memory.size(0), -1, -1)

        out_att = self.m_attn(query, query, query)

        out = self.ln(out_att[0] + query)

        cross_att = self.cross_attn(out, memory, memory)

        out = self.ln(out + cross_att[0])

        out_l1 = self.l1(out)

        out_l1 = self.relu(out_l1)

        out = self.ln(out + out_l1)

        out = torch.mean(out, dim=1)

        out_l2 = self.l2(out)

        out_l3 = self.l3(out_l2)

        return out_l3


class SentimentTransformer(nn.Module):
    def __init__(
        self,
        vocab_size,
        input_units,
        time_steps,
        num_heads,
        hidden_units,
        num_classes,
    ):
        super().__init__()
        self.encoder = Transformer_Encoder(
            vocab_size, input_units, time_steps, num_heads
        )
        self.decoder = Transformer_Decoder(
            input_units, num_heads, hidden_units, num_classes
        )

    def forward(self, input_tensor):
        memory = self.encoder(input_tensor)
        return self.decoder(memory)


def build_model(vocab_size):
    """按 config 中的超参数构造完整分类网络。"""
    return SentimentTransformer(
        vocab_size,
        INPUT_UNITS,
        TIME_STEPS,
        NUM_HEADS,
        HIDDEN_UNITS,
        NUM_CLASSES,
    )


def check_attention():
    """用相同参数与 PyTorch MultiheadAttention 对照输出、注意力与梯度。"""
    torch.manual_seed(42)
    ref = torch.nn.MultiheadAttention(INPUT_UNITS, NUM_HEADS, batch_first=True)
    layer = MultiHeadAttention(INPUT_UNITS, NUM_HEADS)
    layer.load_state_dict(ref.state_dict())
    for n, m in [(TIME_STEPS, TIME_STEPS), (1, TIME_STEPS), (1, 1)]:
        q = torch.randn(3, n, INPUT_UNITS)
        k = q if n == m else torch.randn(3, m, INPUT_UNITS)
        for x in (ref, layer):
            x.zero_grad()
            x(q, k, k)[0].square().sum().backward()
        torch.testing.assert_close(layer(q, k, k), ref(q, k, k))
        for a, b in zip(layer.parameters(), ref.parameters()):
            torch.testing.assert_close(a.grad, b.grad, atol=1e-5, rtol=1e-4)
        print(f"Q={n}, K={m}  输出、注意力与参数梯度一致")


if __name__ == "__main__":
    check_attention()
