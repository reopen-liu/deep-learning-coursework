import argparse
from pathlib import Path
import torch
from load import data
from model import Transformer
from train import train
from test import evaluate, predict


def main():
    parser = argparse.ArgumentParser(description="中文短评情感分类（CPU）")
    parser.add_argument("--epochs", type=int, default=0, help="重新训练的轮数，默认读取已有权重")
    parser.add_argument("texts", nargs="*")
    args = parser.parse_args()
    torch.manual_seed(42)
    torch.set_num_threads(2)
    vocab, training, testing = data()
    model = Transformer(len(vocab) + 3)
    checkpoint = Path(__file__).with_name("sentiment.pt")
    if args.epochs > 0:
        train(model, training, args.epochs)
        torch.save(model.state_dict(), checkpoint)
    elif checkpoint.exists():
        model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    else:
        print("随机初始化，仅演示前向传播。可使用 --epochs 15 训练。")
    evaluate(model, testing)
    predict(model, vocab, args.texts or ["这部剧很好看", "这部剧不好看", "这个游戏太无聊了", "我很喜欢"])


if __name__ == "__main__":
    main()
