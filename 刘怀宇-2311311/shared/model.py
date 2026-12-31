"""所有推理都走本机同一个 Ollama 标签。"""

import base64
import io
import json

import httpx
from PIL import Image, ImageOps

MODEL = "qwen3.5:4b"
HOST = "http://127.0.0.1:11434"


def image64(data):
    with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as img:
        if img.width * img.height > 24_000_000:
            raise ValueError("图片超过 2400 万像素，请缩小后重试")
        img.thumbnail((1600, 1600))
        output = io.BytesIO()
        ImageOps.exif_transpose(img).convert("RGB").save(output, "JPEG", quality=92)
        return base64.b64encode(output.getvalue()).decode()


async def generate(messages, *, tools=None, temperature=0.2, limit=1600):
    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": True,
        "think": False,
        "options": {"num_ctx": 16384, "num_predict": limit, "temperature": temperature},
    }
    if tools:
        payload["tools"] = tools
    async with (
        httpx.AsyncClient(timeout=240, trust_env=False) as client,
        client.stream("POST", HOST + "/api/chat", json=payload) as res,
    ):
        if res.is_error:
            await res.aread()
            raise ValueError(res.json().get("error", "推理失败"))
        async for line in res.aiter_lines():
            item = json.loads(line)
            if "error" in item:
                raise ValueError(item["error"])
            msg = item.get("message", {})
            if msg.get("content"):
                yield {"text": msg["content"]}
            if msg.get("tool_calls"):
                yield {"calls": msg["tool_calls"]}
            if item.get("done"):
                seconds = item.get("eval_duration", 0) / 1e9
                yield {
                    "tokens": item.get("eval_count", 0),
                    "seconds": seconds,
                    "truncated": item.get("done_reason") == "length",
                }
                return
        raise ValueError("模型连接提前结束")
