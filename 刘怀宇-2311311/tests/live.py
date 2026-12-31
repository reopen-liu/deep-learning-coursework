"""启动三个服务后调用。打印实际输出并检查关键事实，生成式回答措辞可能不同。"""

import json
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]


def ask(hw, question, filenames=(), history=()):
    files = [
        ("files", (name, (ROOT / f"HW{hw}" / "examples" / name).read_bytes()))
        for name in filenames
    ]
    with httpx.stream(
        "POST",
        f"http://127.0.0.1:800{hw}/ask",
        trust_env=False,
        timeout=300,
        headers={"X-Local": "1"},
        files=files,
        data={"question": question, "temperature": "0", "history": json.dumps(history)},
    ) as r:
        r.raise_for_status()
        events = [json.loads(line) for line in r.iter_lines()]
    answer = "".join(e.get("text", "") for e in events)
    print(f"HW{hw}", question)
    for event in events:
        if "error" in event:
            raise RuntimeError(event["error"])
        if "step" in event:
            print("  ", event["step"], event["detail"])
    print(answer, flush=True)
    assert answer and events[-1]["html"]
    return answer, {e["step"] for e in events if "step" in e}


if __name__ == "__main__":
    answer, _ = ask(
        2,
        "我刚才的实验编号是多少？只给出编号。",
        history=[
            {"role": "user", "content": "本次实验编号是 DL-731。"},
            {"role": "assistant", "content": "已记录。"},
        ],
    )
    assert "731" in answer
    answer, _ = ask(3, "验证集准确率最高是多少？只给出百分数。", ["accuracy.png"])
    assert "82" in answer
    notes = ["attention.md", "decoder.md"]
    answer, steps = ask(
        4, "查阅自注意力笔记，用计算器求每头的维度，只写算式和出处。", notes
    )
    assert (
        "7" in answer
        and "calculate" in steps
        and steps.intersection({"read_passage", "search_notes"})
    )
    answer, steps = ask(
        4, "对比自注意力和交叉注意力中 Q、K、V 的来源，注明出处。", notes
    )
    assert "编码器" in answer and "解码器" in answer
