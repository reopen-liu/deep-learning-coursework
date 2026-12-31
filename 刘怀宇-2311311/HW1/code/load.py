"""从权重恢复模型，并在测试集上评估。"""

import argparse

import torch

from config import MODEL_PATH
from data import get_dataloaders
from model import build_model


def load_model(weights=MODEL_PATH, vocab_size=None):
    """构造网络并载入权重，返回处于评估模式的模型。"""
    if vocab_size is None:
        _, _, vocab_size = get_dataloaders()
    model = build_model(vocab_size)
    model.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
    model.eval()
    return model


def test(weights=MODEL_PATH):
    _, test_loader, vocab_size = get_dataloaders()
    model = load_model(weights, vocab_size)

    n_samples = 0
    n_correct = 0
    with torch.no_grad():
        for inputs, labels in test_loader:
            outputs = model(inputs)
            predictions = outputs.argmax(1)
            n_samples += labels.size(0)
            n_correct += (predictions == labels).sum().item()

    acc = 100.0 * n_correct / n_samples
    print(f"测试集准确率: {acc:.2f}%")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="载入权重并测试 IMDb 情感分类模型")
    parser.add_argument("--weights", default=MODEL_PATH)
    test(parser.parse_args().weights)
