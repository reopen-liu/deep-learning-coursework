"""不需要网络和模型权重的回归测试。"""

import asyncio
import io
import json
import unittest
from unittest.mock import patch

import pymupdf
from docx import Document
from fastapi.testclient import TestClient
from pptx import Presentation

from HW2.app import app as chat
from HW3.app import app as vision
from HW4.app import app as agent
from HW4.library import Passage, ingest, search
from HW4.task import calculate, run
from shared.model import image64
from shared.server import ROOT, md


class LocalTests(unittest.TestCase):
    def test_calculator(self):
        self.assertEqual(calculate("(56 / 8 + 1) * -2"), -16)
        for bad in ["a+3", "open('x')", "2**100", "9" * 125]:
            with self.assertRaises(ValueError):
                calculate(bad)

    def test_search(self):
        docs = [Passage("a", "多头注意力与位置编码"), Passage("b", "CNN 图像分类")]
        self.assertEqual(search(docs, "位置编码"), [0])
        self.assertEqual(search(docs, "cnn"), [1])
        self.assertEqual(search(docs, "RNN"), [])

    def test_documents(self):
        word = Document()
        word.add_paragraph("解码器")
        ppt = Presentation()
        ppt.slides.add_slide(ppt.slide_layouts[0]).shapes.title.text = "自注意力"
        files = [("test.md", ("X" * 700).encode())]
        for name, doc in [("a.docx", word), ("b.pptx", ppt)]:
            out = io.BytesIO()
            doc.save(out)
            files.append((name, out.getvalue()))
        with pymupdf.open() as pdf:
            pdf.new_page().insert_text((20, 60), "attention")
            files.append(("test.pdf", pdf.tobytes()))
        result = asyncio.run(ingest(files))
        self.assertEqual(len(result), 5)
        self.assertEqual(result[-1].text, "attention")
        self.assertIn("第 1 页", result[-1].source)
        self.assertEqual(result[2].text, "解码器")
        self.assertEqual(result[3].text, "自注意力")

    def test_routes(self):
        for app in [chat, vision, agent]:
            client = TestClient(app)
            self.assertEqual(client.get("/").status_code, 200)
            self.assertEqual(client.post("/ask").status_code, 403)
            self.assertEqual(
                client.post("/ask", headers={"X-Local": "1"}).status_code, 400
            )
        data = (
            TestClient(agent)
            .post("/export", data={"answer": "# 复习\n每头 7 维"})
            .content
        )
        self.assertEqual(Document(io.BytesIO(data)).paragraphs[-1].text, "每头 7 维")

    def test_image_and_render(self):
        self.assertTrue(image64((ROOT / "HW3/examples/accuracy.png").read_bytes()))
        self.assertNotIn("<script>", md.render("<script>1</script>"))
        self.assertNotIn("<img", md.render("![x](https://example.org/img)"))

    def test_agent_loop(self):
        calls = []

        async def fake(messages, **options):
            calls.append(messages[-1]["content"])
            if len(calls) == 1:
                yield {
                    "calls": [
                        {
                            "function": {
                                "name": "read_passage",
                                "arguments": {"number": 1},
                            }
                        }
                    ]
                }
            else:
                yield {"text": "第一段 [1]"}
            yield {"tokens": 1}

        async def collect():
            return [e async for e in run("总结", [], [("note.md", b"first")], 0)]

        with patch("HW4.task.generate", fake):
            result = asyncio.run(collect())
        self.assertIn("first", calls[-1])
        self.assertEqual(result[-1]["text"], "第一段 [1]")

    def test_required_calculator(self):
        async def fake(messages, **options):
            if messages[-1]["role"] == "user" and len(messages) == 2:
                yield {
                    "calls": [
                        {
                            "function": {
                                "name": "read_passage",
                                "arguments": {"number": 1},
                            }
                        }
                    ]
                }
            else:
                yield {"text": "心算得到 4"}
            yield {"tokens": 1}

        async def collect():
            return [e async for e in run("用计算器求和", [], [("note.md", b"2+2")], 0)]

        with (
            patch("HW4.task.generate", fake),
            self.assertRaisesRegex(ValueError, "计算器"),
        ):
            asyncio.run(collect())

    def test_stream(self):
        async def fake(messages, **options):
            self.assertEqual(messages[-2]["content"], "记住 12")
            yield {"text": "**12**"}
            yield {"seconds": 0.5, "tokens": 5}

        with patch("HW2.task.generate", fake):
            res = TestClient(chat).post(
                "/ask",
                data={
                    "question": "数字是多少？",
                    "history": json.dumps([{"role": "user", "content": "记住 12"}]),
                },
                headers={"X-Local": "1"},
            )
        events = [json.loads(line) for line in res.text.splitlines()]
        self.assertIn("<strong>12</strong>", events[-1]["html"])
        self.assertEqual(events[-1]["speed"], 10)


if __name__ == "__main__":
    unittest.main()
