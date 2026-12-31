from shared.model import generate


async def run(question, history, files, temperature):
    messages = [
        {
            "role": "system",
            "content": "你是中文学习助手，回答简洁准确。代码使用 Markdown 代码块，公式使用纯文本。",
        },
        *history,
        {"role": "user", "content": question},
    ]
    async for event in generate(messages, temperature=temperature):
        yield event
