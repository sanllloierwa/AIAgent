# -*- coding: utf-8 -*-
"""Generate flow diagrams used by the redesigned project deck."""
from pathlib import Path
import math
import re

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
_font_cache = {}


def get_font(size, bold=False):
    key = (int(size), bool(bold))
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, int(size))
    return _font_cache[key]


def wrap_text(text, fnt, max_width):
    lines = []
    for raw in str(text).split("\n"):
        tokens = re.findall(r"[A-Za-z0-9_][A-Za-z0-9_./+#\-]*|\s+|.", raw)
        cur = ""
        for tok in tokens:
            if tok.isspace():
                if cur and fnt.getlength(cur + " ") <= max_width:
                    cur += " "
                continue
            cand = cur + tok
            if fnt.getlength(cand) <= max_width:
                cur = cand
            else:
                if cur.strip():
                    lines.append(cur.rstrip())
                    cur = tok.lstrip()
                else:
                    piece = ""
                    for ch in tok:
                        if fnt.getlength(piece + ch) <= max_width:
                            piece += ch
                        else:
                            if piece:
                                lines.append(piece)
                            piece = ch
                    cur = piece
        if cur.strip():
            lines.append(cur.rstrip())
    return lines


def arrow(draw, x1, y1, x2, y2, color="#A9BCD0", width=6, head=18, both=False):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length == 0:
        return
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    if both:
        sx, sy = x1 + ux * head * 0.6, y1 + uy * head * 0.6
    else:
        sx, sy = x1, y1
    ex, ey = x2 - ux * head * 0.6, y2 - uy * head * 0.6
    draw.line([(sx, sy), (ex, ey)], fill=color, width=width)
    draw.polygon([(x2, y2), (x2 - ux * head + px * head * 0.55, y2 - uy * head + py * head * 0.55),
                  (x2 - ux * head - px * head * 0.55, y2 - uy * head - py * head * 0.55)], fill=color)
    if both:
        draw.polygon([(x1, y1), (x1 + ux * head + px * head * 0.55, y1 + uy * head + py * head * 0.55),
                      (x1 + ux * head - px * head * 0.55, y1 + uy * head - py * head * 0.55)], fill=color)


def center_block(draw, x, y, w, h, title, sub=None, tsize=36, ssize=26,
                 tcolor="#1B2A3A", scolor="#6B7A8C", pad=20, bold_title=True):
    tf = get_font(tsize, bold_title)
    sf = get_font(ssize, False)
    tl = wrap_text(title, tf, w - 2 * pad)
    sl = wrap_text(sub, sf, w - 2 * pad) if sub else []
    lh_t = tsize * 1.18
    lh_s = ssize * 1.18
    gap = 8
    total = len(tl) * lh_t + (gap + len(sl) * lh_s if sl else 0)
    top = y + (h - total) / 2
    for i, line in enumerate(tl):
        draw.text((x + w / 2, top + lh_t * (i + 0.5)), line, font=tf, fill=tcolor, anchor="mm")
    off = top + len(tl) * lh_t + gap
    for i, line in enumerate(sl):
        draw.text((x + w / 2, off + lh_s * (i + 0.5)), line, font=sf, fill=scolor, anchor="mm")


def card(draw, x, y, w, h, fill="#FFFFFF", outline="#CED8E4", radius=26, width=3):
    draw.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill, outline=outline, width=width)


# ---------------------------------------------------------------------------
# Asset 1: traditional manual workflow
# ---------------------------------------------------------------------------
W1, H1 = 2800, 980
img = Image.new("RGB", (W1, H1), "#FFFFFF")
d = ImageDraw.Draw(img)

# lane panels
d.rounded_rectangle([40, 30, 2760, 420], radius=32, fill="#FFF8F2")
d.rounded_rectangle([40, 470, 2760, 830], radius=32, fill="#F2F9FE")

# lane labels
d.ellipse([78, 140, 228, 290], fill="#E67E22")
d.text((153, 215), "人", font=get_font(60, True), fill="#FFFFFF", anchor="mm")
d.rounded_rectangle([70, 550, 230, 720], radius=26, fill="#2E86AB")
d.text((150, 635), "软件", font=get_font(50, True), fill="#FFFFFF", anchor="mm")

step_xs = [260, 650, 1040, 1430, 1820, 2210]
step_labels = ["选题 / 资料", "写大纲", "逐页写内容", "模板 / 排版 / 配图", "校对 / 修改", "导出"]
tool_labels = ["浏览器 / 搜索", "文档编辑器", "文档编辑器", "模板 / 图片工具", "预览 / 编辑器", "文件导出"]
card_w, step_y, step_h = 360, 105, 220
tool_y, tool_h = 545, 185

for i, x in enumerate(step_xs):
    card(d, x, step_y, card_w, step_h, fill="#FFFFFF", outline="#EBCBA8", radius=24)
    center_block(d, x, step_y, card_w, step_h, step_labels[i], None, tsize=38, ssize=24)
    card(d, x, tool_y, card_w, tool_h, fill="#FFFFFF", outline="#C9DDF2", radius=24)
    center_block(d, x, tool_y, card_w, tool_h, tool_labels[i], None, tsize=32, ssize=22)
    cx = x + card_w / 2
    arrow(d, cx, step_y + step_h + 4, cx, tool_y - 4, color="#A9BCD0", width=6, head=18, both=True)
    if i < len(step_xs) - 1:
        arrow(d, x + card_w + 6, step_y + step_h / 2, step_xs[i + 1] - 6, step_y + step_h / 2,
              color="#A9BCD0", width=5, head=16)

d.text((1400, 900), "人与软件：直接操作，逐页修改", font=get_font(30, True),
       fill="#6B7A8C", anchor="mm")
img.save(OUT_DIR / "manual_flow.png", "PNG", optimize=True)

# ---------------------------------------------------------------------------
# Asset 2: market agent paths vs this project
# ---------------------------------------------------------------------------
W2, H2 = 3000, 1120
img = Image.new("RGB", (W2, H2), "#FFFFFF")
d = ImageDraw.Draw(img)

# left labels
card(d, 50, 35, 420, 360, fill="#EEF2F6", outline="#DCE5EE", radius=30)
center_block(d, 50, 35, 420, 360, "市场 PPT Agent", "（部分）\n常见生成路径", tsize=34, ssize=24, tcolor="#394B5D", bold_title=True)
card(d, 50, 445, 420, 445, fill="#FFF4E8", outline="#F0D4B8", radius=30)
center_block(d, 50, 445, 420, 445, "本项目\nPPT Agent", "生成—编辑—导出", tsize=34, ssize=24, tcolor="#A5560E", bold_title=True)

# market row labels
d.text((520, 34), "A · 单次生成", font=get_font(26, True), fill="#5B6B7C")
d.text((520, 234), "B · 多智能体 / 渲染反馈", font=get_font(26, True), fill="#5B6B7C")

market_a = [
    (510, 500, "输入需求"),
    (1090, 980, "Agent 生成整份"),
    (2140, 660, "导出"),
]
for x, w, label in market_a:
    card(d, x, 78, w, 130, fill="#F8FAFD", outline="#CED8E4", radius=24)
    center_block(d, x, 78, w, 130, label, None, tsize=34)
for i in range(len(market_a) - 1):
    x1 = market_a[i][0] + market_a[i][1] + 6
    x2 = market_a[i + 1][0] - 6
    arrow(d, x1, 143, x2, 143, color="#A9BCD0", width=5, head=16)

market_b = [
    (510, 430, "输入需求"),
    (1000, 600, "并行 Agent / 研究"),
    (1660, 600, "渲染 / 反馈"),
    (2320, 480, "导出"),
]
for x, w, label in market_b:
    card(d, x, 276, w, 130, fill="#F8FAFD", outline="#CED8E4", radius=24)
    center_block(d, x, 276, w, 130, label, None, tsize=30)
for i in range(len(market_b) - 1):
    x1 = market_b[i][0] + market_b[i][1] + 6
    x2 = market_b[i + 1][0] - 6
    arrow(d, x1, 341, x2, 341, color="#A9BCD0", width=5, head=16,
          both=(i == 1))

# our lane
our = [
    (510, 280, "输入需求", "#F8FAFD", "#CED8E4"),
    (830, 380, "生成框架", "#F8FAFD", "#CED8E4"),
    (1250, 320, "用户确认", "#FFE7CC", "#E67E22"),
    (1610, 380, "逐页生成", "#F8FAFD", "#CED8E4"),
    (2030, 340, "用户编辑", "#FFE7CC", "#E67E22"),
    (2410, 440, "导出 HTML", "#17324D", "#17324D"),
]
for i, (x, w, label, fill, outline) in enumerate(our):
    card(d, x, 505, w, 160, fill=fill, outline=outline, radius=24)
    tcolor = "#FFFFFF" if fill == "#17324D" else "#1B2A3A"
    center_block(d, x, 505, w, 160, label, None, tsize=30, tcolor=tcolor)
for i in range(len(our) - 1):
    x1 = our[i][0] + our[i][1] + 4
    x2 = our[i + 1][0] - 4
    arrow(d, x1, 585, x2, 585, color="#A9BCD0", width=5, head=16,
          both=(i in (1, 3)))

# JSON Deck bar
card(d, 510, 760, 2340, 150, fill="#17324D", outline="#17324D", radius=26)
center_block(d, 510, 760, 2340, 150, "JSON Deck · decks/<id>.json",
             "生成 / 编辑 / 导出共用同一份数据", tsize=34, ssize=25,
             tcolor="#FFFFFF", scolor="#DCE7F5")
# vertical data arrows
for i in (1, 3, 4, 5):
    cx = our[i][0] + our[i][1] / 2
    arrow(d, cx, 671, cx, 753, color="#A9BCD0", width=5, head=15, both=True)

# legend
d.rounded_rectangle([520, 984, 590, 1020], radius=10, fill="#FFE7CC", outline="#E67E22", width=2)
d.text((610, 1000), "橙色：用户参与的额外路径", font=get_font(25, False), fill="#6B7A8C")
d.rounded_rectangle([1300, 984, 1370, 1020], radius=10, fill="#F8FAFD", outline="#CED8E4", width=2)
d.text((1390, 1000), "灰蓝：Agent 生成 / 渲染", font=get_font(25, False), fill="#6B7A8C")
img.save(OUT_DIR / "agent_paths.png", "PNG", optimize=True)

# ---------------------------------------------------------------------------
# Asset 3: mainline + user flow for the design slide
# ---------------------------------------------------------------------------
W3, H3 = 1600, 1180
img = Image.new("RGB", (W3, H3), "#FFFFFF")
d = ImageDraw.Draw(img)

steps = [
    ("① 新建", "主题 / 章节数 / 初始样板", "#FFFFFF", "#CED8E4"),
    ("② 生成框架", "标题 / 章节 / 页面标题", "#FFFFFF", "#CED8E4"),
    ("③ 逐页生成", "全部 / 本节 / 生成此页", "#FFFFFF", "#CED8E4"),
    ("④ 编辑", "画布 / 对话 / 主题", "#FFF4E8", "#E67E22"),
    ("⑤ 导出", "Reveal.js HTML", "#FFFFFF", "#CED8E4"),
]
xs, ws = 70, 780
ys = [55, 275, 495, 715, 935]
hs = 160
for i, (title, sub, fill, outline) in enumerate(steps):
    y = ys[i]
    card(d, xs, y, ws, hs, fill=fill, outline=outline, radius=26)
    center_block(d, xs, y, ws, hs, title, sub, tsize=38, ssize=26)
    if i < len(steps) - 1:
        arrow(d, xs + ws / 2, y + hs + 6, xs + ws / 2, ys[i + 1] - 6,
              color="#A9BCD0", width=6, head=16)
    # data link to JSON bar
    arrow(d, xs + ws + 6, y + hs / 2, 1054, y + hs / 2,
          color="#A9BCD0", width=5, head=15, both=True)

# JSON Deck bar
card(d, 1060, 55, 460, 1040, fill="#17324D", outline="#17324D", radius=26)
d.text((1290, 185), "JSON Deck", font=get_font(44, True), fill="#FFFFFF", anchor="mm")
d.text((1290, 255), "decks/<id>.json", font=get_font(27, False), fill="#DCE7F5", anchor="mm")
d.text((1290, 330), "Slide IR 当前实现", font=get_font(24, False), fill="#9FB3CC", anchor="mm")
for j, line in enumerate(["章节", "页面 / 版式", "内容 / 备注", "主题令牌"]):
    d.text((1290, 440 + j * 62), line, font=get_font(28, True), fill="#FFFFFF", anchor="mm")
d.text((1290, 850), "生成 · 编辑", font=get_font(26, False), fill="#9FB3CC", anchor="mm")
d.text((1290, 900), "· 导出共用", font=get_font(26, False), fill="#9FB3CC", anchor="mm")

img.save(OUT_DIR / "mainline_flow.png", "PNG", optimize=True)

print("Saved:", *(str(p) for p in [OUT_DIR / "manual_flow.png", OUT_DIR / "agent_paths.png", OUT_DIR / "mainline_flow.png"]), sep="\n")
