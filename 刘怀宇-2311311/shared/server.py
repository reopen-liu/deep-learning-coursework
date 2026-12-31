import io
import json
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound
from starlette.middleware.trustedhost import TrustedHostMiddleware

from shared.model import HOST, MODEL

WEB = Path(__file__).parent / "web"
ROOT = WEB.parents[1]


def code(text, lang, attrs):
    try:
        return highlight(text, get_lexer_by_name(lang), HtmlFormatter(nowrap=True))
    except ClassNotFound:
        return ""


md = (
    MarkdownIt("commonmark", {"html": False, "highlight": code})
    .enable("table")
    .disable("image")
)


def line(**event):
    return json.dumps(event, ensure_ascii=False) + "\n"


async def stream(handler, question, history, files, temperature):
    started = time.monotonic()
    answer = ""
    tokens = 0
    seconds = 0
    try:
        async for event in handler(question, history, files, temperature):
            answer += event.get("text", "")
            tokens += event.get("tokens", 0)
            seconds += event.get("seconds", 0)
            yield line(**event)
        if not answer.strip():
            raise ValueError("模型没有返回文字，请换一种问法")
        yield line(
            html=md.render(answer),
            elapsed=round(time.monotonic() - started, 1),
            speed=round(tokens / seconds, 1) if seconds else 0,
        )
    except httpx.HTTPError:
        yield line(
            error="无法连接本地模型或推理超时。请检查 ollama serve 和 ollama list。"
        )
    except ValueError as e:
        yield line(error=str(e)[:300])
    except Exception:
        import logging

        logging.getLogger(__name__).exception("处理失败")
        yield line(error="文件解析或推理失败，请检查格式并重试。")


def create_app(number, handler):
    app = FastAPI(docs_url=None, redoc_url=None)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )
    app.mount("/static", StaticFiles(directory=WEB))
    if number != 2:
        app.mount("/examples", StaticFiles(directory=ROOT / f"HW{number}" / "examples"))

    @app.get("/")
    def home():
        return FileResponse(WEB / "index.html")

    @app.get("/info")
    async def info():
        ready = False
        try:
            async with httpx.AsyncClient(timeout=3, trust_env=False) as client:
                tags = (await client.get(HOST + "/api/tags")).json()
                ready = any(x["name"] == MODEL for x in tags["models"])
        except (httpx.HTTPError, ValueError, KeyError):
            pass
        return {"number": number, "model": MODEL, "ready": ready}

    @app.post("/ask")
    async def ask(request: Request):
        if request.headers.get("x-local") != "1":
            raise HTTPException(403)
        if int(request.headers.get("content-length", 0)) > 26 * 1024**2:
            raise HTTPException(413, "文件合计不能超过 25 MB")
        async with request.form(max_files=6) as form:
            question = str(form.get("question", "")).strip()
            if not 1 <= len(question) <= 3000:
                raise HTTPException(400, "请输入 1–3000 字的问题")
            try:
                temperature = float(form.get("temperature", 0.3))
                if not 0 <= temperature <= 1:
                    raise ValueError
                turns = json.loads(form.get("history", "[]"))
                history = [
                    {"role": x["role"], "content": str(x["content"])[:1000]}
                    for x in turns[-6:]
                    if x["role"] in ("assistant", "user")
                ]
            except (KeyError, ValueError, TypeError):
                raise HTTPException(400, "会话格式有误")
            uploads = form.getlist("files")
            if any(not getattr(x, "filename", None) for x in uploads):
                raise HTTPException(400, "文件缺少文件名")
            files = [(x.filename, await x.read()) for x in uploads]
        if sum(len(b) for _, b in files) > 25 * 1024**2:
            raise HTTPException(413, "文件合计不能超过 25 MB")
        return StreamingResponse(
            stream(handler, question, history, files, temperature),
            media_type="application/x-ndjson",
        )

    if number == 4:

        @app.post("/export")
        def export(answer: str = Form(max_length=30000)):
            from docx import Document

            doc = Document()
            doc.add_heading("学习报告", 0)
            for row in answer.splitlines():
                row = row.replace("**", "").strip()
                if row.startswith("#"):
                    doc.add_heading(
                        row.lstrip("# "), min(3, len(row) - len(row.lstrip("#")))
                    )
                elif row:
                    doc.add_paragraph(row)
            out = io.BytesIO()
            doc.save(out)
            return Response(
                out.getvalue(),
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )

    return app
