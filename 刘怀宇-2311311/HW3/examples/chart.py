"""生成视觉问答用的合成实验图，数据仅供读图测试。"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

im = Image.new("RGB", (1000, 680), "#faf9f3")
draw = ImageDraw.Draw(im)
ink = "#172c35"
grey = "#657378"
blue = "#435bc5"
orange = "#de6335"


def label(x, y, value, size, color=ink, bold=False):
    try:
        font = ImageFont.truetype("Arial Bold.ttf" if bold else "Arial.ttf", size)
    except OSError:
        font = ImageFont.load_default(size)
    draw.text((x, y), str(value), font=font, fill=color, anchor="lm")


label(56, 55, "EXPERIMENT    /    03", 20, blue, True)
label(56, 119, "Accuracy by epoch", 48, ink, True)
for i, (color, name) in enumerate([(blue, "Training"), (orange, "Validation")]):
    x = 550 + i * 189
    draw.ellipse((x, 167, x + 18, 185), fill=color)
    label(x + 30, 176, name, 22)
for i in range(5):
    y = 230 + i * 90
    draw.line((124, y, 926, y), fill="#d1d6d0", width=2)
    label(47, y, f"{100 - i * 10}%", 20, grey)
for i in range(6):
    label(144 + i * 150, 635, i + 1, 23, grey)
for vals, color, offset in [
    ([68, 76, 84, 90, 94, 97], blue, -33),
    ([64, 72, 78, 82, 80, 77], orange, 33),
]:
    points = [(150 + i * 150, 230 + (100 - v) * 9) for i, v in enumerate(vals)]
    draw.line(points, fill=color, width=6)
    for (x, y), v in zip(points, vals):
        draw.ellipse(
            (x - 10, y - 10, x + 10, y + 10), fill=color, outline="white", width=3
        )
        label(x - 17, y + offset, v, 22, color, True)
im.save(Path(__file__).with_name("accuracy.png"))
