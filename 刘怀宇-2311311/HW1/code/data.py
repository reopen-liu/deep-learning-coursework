import re

import torch
from config import BATCH_SIZE, TIME_STEPS
from datasets import load_dataset
from torch.utils.data import DataLoader, TensorDataset

PATTERN = re.compile(r"[a-z']+")


def tokenize(text):
    return PATTERN.findall(text.lower())


def encode(text, vocab):
    ids = [vocab.get(word, 1) for word in tokenize(text)[:TIME_STEPS]]
    return ids + [0] * (TIME_STEPS - len(ids))


def get_dataloaders():
    dataset = load_dataset("stanfordnlp/imdb")

    train_data = dataset["train"]
    test_data = dataset["test"]

    X_train = train_data["text"]
    y_train = train_data["label"]
    X_test = test_data["text"]
    y_test = test_data["label"]

    vocab = {"<pad>": 0, "<unk>": 1}
    for word in sorted({word for text in X_train for word in tokenize(text)}):
        vocab[word] = len(vocab)

    X_train = torch.tensor([encode(text, vocab) for text in X_train], dtype=torch.long)
    X_test = torch.tensor([encode(text, vocab) for text in X_test], dtype=torch.long)
    y_train = torch.tensor(y_train, dtype=torch.long)
    y_test = torch.tensor(y_test, dtype=torch.long)

    train_dataset = TensorDataset(X_train, y_train)
    test_dataset = TensorDataset(X_test, y_test)
    train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
    test_loader = DataLoader(test_dataset, batch_size=BATCH_SIZE, shuffle=False)
    return train_loader, test_loader, len(vocab)
