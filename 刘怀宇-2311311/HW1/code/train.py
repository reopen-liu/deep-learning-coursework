"""训练 IMDb 情感分类模型。"""

import argparse
from pathlib import Path

import torch
from torch import nn, optim

from config import EPOCHS, LEARNING_RATE, MODEL_PATH
from data import get_dataloaders
from load import test
from model import build_model


def train(output=MODEL_PATH):
    if Path(output).exists():
        raise FileExistsError("已有同名权重，请用 --output 指定新路径")
    torch.manual_seed(42)
    train_loader, _, vocab_size = get_dataloaders()
    model = build_model(vocab_size)
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)

    for epoch in range(EPOCHS):
        model.train()
        total_loss = 0.0
        correct = 0
        for inputs, labels in train_loader:
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * labels.size(0)
            correct += (outputs.argmax(1) == labels).sum().item()

        print(
            f"Epoch [{epoch + 1}/{EPOCHS}], Loss: {total_loss / len(train_loader.dataset):.4f}, "
            f"Accuracy: {correct / len(train_loader.dataset):.2%}"
        )

    torch.save(model.state_dict(), output)
    print(f"模型已保存到 {output}")


def main():
    parser = argparse.ArgumentParser(description="训练或测试 IMDb 情感分类模型")
    parser.add_argument("--output", default=MODEL_PATH, help="训练权重的保存路径")
    parser.add_argument("--weights", default=MODEL_PATH, help="测试时载入的权重")
    parser.add_argument("--test", action="store_true", help="只测试，不训练")
    args = parser.parse_args()
    if args.test:
        test(args.weights)
    else:
        train(args.output)


if __name__ == "__main__":
    main()
