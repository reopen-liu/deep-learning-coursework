import torch
from load import LABELS, encode


@torch.inference_mode()
def evaluate(model, batches):
    model.eval()
    correct = sum((model(x).argmax(1) == y).sum().item() for x, y in batches)
    n = len(batches.dataset)
    print(f"合成测试集准确率 {correct}/{n} ({correct/n:.1%})")


@torch.inference_mode()
def predict(model, vocab, texts):
    model.eval()
    x = torch.tensor([encode(s, vocab) for s in texts])
    for text, logits in zip(texts, model(x)):
        print(f"{text} → {LABELS[logits.argmax()]}  正面概率 {logits.softmax(0)[1]:.1%}")
