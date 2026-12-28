# -*- coding: utf-8 -*-
"""Draw a comparison infographic: General Agent vs other PPTAgents vs MajorAgent Studio."""
from pathlib import Path
import math
import re

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "MajorAgent_技术结构对比.png"

W, H = 3200, 2400
BG = "#F4F7FB"
WHITE = "#FFFFFF"
INK = "#1B2A3A"
NAVY = "#17324D"
NAVY_2 = "#1F4E79"
ACCENT = "#E67E22"
GRAY = "#5B6B7C"
MUTED = "#6B7A8C"
LINE = "#DDE6EF"
SHADOW = "#E1E9F2"
GENERAL = "#5B6B7C"
GENERAL_LIGHT = "#EEF2F6"
TEAL = "#139A8C"
TEAL_LIGHT = "#E6F6F3"
TEAL_BORDER = "#BFE5DE"
PURPLE = "#7C5CBF"
PURPLE_LIGHT = "#F1ECFA"
PURPLE_BORDER = "#DDD0F0"
BLUE = "#3B6FD8"
BLUE_LIGHT = "#EAF1FD"
BLUE_BORDER = "#CAD9F5"
ORANGE_LIGHT = "#FFF4E8"
ORANGE_BORDER = "#F1D3B2"

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
_font_cache = {}


def get_font(size, bold=False):
    key = (int(size), bool(bold))
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, int(size))
    return _font_cache[key]


img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)


def shadow_card(x, y, w, h, fill=WHITE, outline=LINE, radius=26, line_width=2, shadow=True):
    if shadow:
        d.rounded_rectangle([x + 7, y + 9, x + w + 7, y + h + 9], radius=radius, fill=SHADOW)
    d.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill, outline=outline, width=line_width)


def card(x, y, w, h, fill=WHITE, outline=LINE, radius=18, line_width=2, shadow=False):
    shadow_card(x, y, w, h, fill=fill, outline=outline, radius=radius, line_width=line_width, shadow=shadow)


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


def draw_centered(x, y, w, h, title, sub=None, tsize=24, ssize=17,
                  tcolor=INK, scolor=GRAY, pad=14):
    tf = get_font(tsize, True)
    sf = get_font(ssize, False)
    tl = wrap_text(title, tf, w - 2 * pad)
    sl = wrap_text(sub, sf, w - 2 * pad) if sub else []
    lh_t = tsize * 1.18
    lh_s = ssize * 1.18
    gap = 6
    total = len(tl) * lh_t + (gap + len(sl) * lh_s if sl else 0)
    top = y + (h - total) / 2
    for i, line in enumerate(tl):
        d.text((x + w / 2, top + lh_t * (i + 0.5)), line, font=tf, fill=tcolor, anchor="mm")
    off = top + len(tl) * lh_t + gap
    for i, line in enumerate(sl):
        d.text((x + w / 2, off + lh_s * (i + 0.5)), line, font=sf, fill=scolor, anchor="mm")


def draw_left_block(x, y, w, h, title, body="", tsize=25, bsize=18,
                    tcolor=INK, bcolor=GRAY, pad=24, line_gap=1.25):
    tf = get_font(tsize, True)
    bf = get_font(bsize, False)
    cur = y + pad
    for line in wrap_text(title, tf, w - 2 * pad):
        d.text((x + pad, cur), line, font=tf, fill=tcolor)
        cur += tsize * line_gap
    if body:
        cur += 6
        for line in wrap_text(body, bf, w - 2 * pad):
            d.text((x + pad, cur), line, font=bf, fill=bcolor)
            cur += bsize * line_gap


def draw_bullets(x, y, w, bullets, size=18, color=INK, bullet_color=None, pad=0, gap=6):
    bf = get_font(size, False)
    bullet_color = bullet_color or color
    cur = y
    for text in bullets:
        lines = wrap_text(text, bf, w - pad - 22)
        d.text((x + pad, cur), "•", font=get_font(size, True), fill=bullet_color)
        for i, line in enumerate(lines):
            d.text((x + pad + 22, cur + i * size * 1.28), line, font=bf, fill=color)
        cur += len(lines) * size * 1.28 + gap
    return cur


def arrow(x1, y1, x2, y2, color, width=7, head=18, both=False):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length == 0:
        return
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    if both:
        sx, sy = x1 + ux * head * 0.7, y1 + uy * head * 0.7
    else:
        sx, sy = x1, y1
    ex, ey = x2 - ux * head * 0.7, y2 - uy * head * 0.7
    d.line([(sx, sy), (ex, ey)], fill=color, width=width)
    # end arrowhead
    d.polygon([(x2, y2), (x2 - ux * head + px * head * 0.55, y2 - uy * head + py * head * 0.55),
               (x2 - ux * head - px * head * 0.55, y2 - uy * head - py * head * 0.55)], fill=color)
    if both:
        d.polygon([(x1, y1), (x1 + ux * head + px * head * 0.55, y1 + uy * head + py * head * 0.55),
                   (x1 + ux * head - px * head * 0.55, y1 + uy * head - py * head * 0.55)], fill=color)


def poly_arrow(points, color, width=7, head=18):
    for i in range(len(points) - 1):
        if i == len(points) - 2:
            arrow(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1],
                  color=color, width=width, head=head)
        else:
            d.line([points[i], points[i + 1]], fill=color, width=width)


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
d.rectangle([0, 0, W, 200], fill=NAVY)
d.rectangle([0, 194, W, 200], fill=ACCENT)
d.rectangle([70, 48, 82, 152], fill=ACCENT)
d.text((110, 45), "通用 Agent、其他 PPTAgent 与本项目技术结构对比",
       font=get_font(62, True), fill=WHITE)
d.text((110, 128), "从 ReAct 推理循环，到多智能体 / 沙箱渲染 / 全栈平台，再到 MajorAgent Studio",
       font=get_font(27, False), fill="#9FB3CC")
d.text((W - 100, 80), "2026.12", font=get_font(24, True), fill="#9FB3CC", anchor="rm")

# ---------------------------------------------------------------------------
# Band 1: General Agent
# ---------------------------------------------------------------------------
shadow_card(70, 230, 3060, 420)
d.text((100, 244), "① 通用 Agent", font=get_font(36, True), fill=GENERAL)
d.text((438, 252), "以 ReAct / 工具调用循环为代表", font=get_font(22, False), fill=MUTED)

general_boxes = [
    (100, 340, 230, "用户目标", "任务 / 问题"),
    (400, 340, 360, "LLM：推理 / 规划", "Thought / Plan"),
    (810, 340, 400, "Action：调用工具", "工具与环境"),
    (1280, 340, 300, "Observation", "执行结果返回"),
    (1640, 340, 330, "LLM：判断 / 总结", "是否完成"),
    (2020, 340, 360, "最终输出", "答案 / 文件 / 操作"),
]
for i, (x, y, w, title, sub) in enumerate(general_boxes):
    is_final = i == len(general_boxes) - 1
    card(x, y, w, 150, fill="#EAF3FB" if is_final else "#F8FAFD",
         outline="#2E86AB" if is_final else "#CED8E4", radius=18)
    draw_centered(x, y, w, 150, title, sub, tsize=25, ssize=17)
for i in range(len(general_boxes) - 1):
    ax1 = general_boxes[i][0] + general_boxes[i][2]
    ax2 = general_boxes[i + 1][0]
    arrow(ax1 + 4, 415, ax2 - 4, 415, color="#8A9AAB", width=7, head=17)

# ReAct loop: judge -> reason
poly_arrow([(1805, 490), (1805, 590), (580, 590), (580, 494)],
           color="#8A9AAB", width=7, head=17)
d.text((1000, 552), "未完成：回到 LLM 继续推理", font=get_font(18, False),
       fill="#7A8A99", anchor="mm")

# General agent side panel
card(2520, 300, 580, 315, fill=GENERAL_LIGHT, outline="#D8E2EC", radius=22)
d.text((2550, 318), "核心机制", font=get_font(26, True), fill=INK)
draw_bullets(2550, 365, 520, [
    "循环：Thought → Action → Observation",
    "记忆：上下文 / 中间状态",
    "工具：搜索、浏览器、代码、文件、API",
    "终止：任务完成或达到轮数上限",
    "代表：ReAct 与多数通用 Agent 框架",
], size=19, gap=4)

d.text((100, 610), "LLM 自主决定调用哪个工具；环境返回的 Observation 回到上下文，驱动下一轮推理。",
       font=get_font(20, False), fill=GRAY)

# ---------------------------------------------------------------------------
# Band 2: Other PPTAgents
# ---------------------------------------------------------------------------
shadow_card(70, 680, 3060, 960)
d.text((100, 694), "② 其他 PPTAgent", font=get_font(36, True), fill=TEAL)
d.text((438, 702), "按技术结构分为三条代表性路线", font=get_font(22, False), fill=MUTED)

lanes = [
    {
        "x": 90, "color": TEAL, "light": TEAL_LIGHT, "border": TEAL_BORDER,
        "title": "多智能体协议型",
        "sub": "MultiAgentPPT ｜ A2A + MCP + ADK",
        "steps": [
            "用户主题",
            "Outline Agent：生成大纲",
            "Split Agent：拆分 Topic",
            "并行 Research Agents：MCP / RAG",
            "Summary Agent：汇总调研内容",
            "Loop PPT Agent：Write / Check（最多重试 3 次）",
            "python-pptx → PPTX",
        ],
        "highlights": {3, 5},
        "foot": "要点：并行调研、Agent 过程状态、流式输出与 PPTX 导出",
    },
    {
        "x": 1110, "color": PURPLE, "light": PURPLE_LIGHT, "border": PURPLE_BORDER,
        "title": "沙箱 + 渲染反馈型",
        "sub": "PPTAgent / DeepPresenter ｜ Docker + Playwright + html2pptx",
        "steps": [
            "用户主题 / 文档",
            "Agent 编排：MCP 工具调用",
            "Docker 沙箱：生成 / 编辑 HTML 页面",
            "Chromium 渲染 + VLM 视觉反馈",
            "迭代修正：按渲染结果继续改",
            "Node.js html2pptx",
            "PPTX",
        ],
        "highlights": {2, 3, 4},
        "foot": "要点：Docker 沙箱、真实渲染反馈、HTML → PPTX",
    },
    {
        "x": 2130, "color": BLUE, "light": BLUE_LIGHT, "border": BLUE_BORDER,
        "title": "全栈 Web 平台型",
        "sub": "LandPPT · Presentation AI ｜ FastAPI / Next.js / PostgreSQL",
        "steps": [
            "文档 / 主题",
            "Web UI：模板 / 主题 / 结构",
            "LLM 编排：LangChain / AI SDK",
            "结构化页面 / 章节数据",
            "浏览器渲染 / 在线编辑",
            "导出：网页 / PDF / PPTX",
        ],
        "highlights": {1, 4},
        "foot": "要点：模板 / 主题、多模型、在线编辑与多格式导出",
    },
]

for lane in lanes:
    x = lane["x"]
    w = 980
    # lane container
    card(x, 760, w, 830, fill="#F9FBFE", outline=lane["border"], radius=22)
    # header
    d.rounded_rectangle([x, 760, x + w, 870], radius=22, fill=lane["light"], outline=lane["border"], width=2)
    d.text((x + 35, 774), lane["title"], font=get_font(29, True), fill=lane["color"])
    d.text((x + 35, 816), lane["sub"], font=get_font(18, False), fill="#4F6072")
    inner_x = x + 40
    inner_w = 900
    steps = lane["steps"]
    is_c = lane["title"] == "全栈 Web 平台型"
    box_h = 88 if is_c else 76
    gap = 20 if is_c else 18
    y = 885
    centers = []
    for idx, label in enumerate(steps):
        h = box_h
        fill = WHITE
        color = INK
        outline = lane["border"]
        if idx in lane["highlights"]:
            fill = lane["light"]
        if idx == len(steps) - 1:
            fill = NAVY
            color = WHITE
            outline = NAVY
        card(inner_x, y, inner_w, h, fill=fill, outline=outline, radius=16)
        draw_centered(inner_x, y, inner_w, h, label, tsize=23, tcolor=color)
        centers.append(y + h / 2)
        if idx < len(steps) - 1:
            arrow(inner_x + inner_w / 2, y + h + 2, inner_x + inner_w / 2, y + h + gap - 2,
                  color=lane["color"], width=6, head=14)
        y += h + gap
    # footnote
    d.text((inner_x, 1552), lane["foot"], font=get_font(19, False), fill=MUTED)

d.text((100, 1604),
       "研究型补充：AutoPresent / SlideCoder（程序化代码生成）｜ Paper2Poster（多智能体 + 视觉反馈）",
       font=get_font(18, False), fill=MUTED)

# ---------------------------------------------------------------------------
# Band 3: This project
# ---------------------------------------------------------------------------
shadow_card(70, 1670, 3060, 520)
band3_title = "③ 本项目：MajorAgent Studio"
band3_title_font = get_font(36, True)
d.text((100, 1682), band3_title, font=band3_title_font, fill=INK)
band3_sub_x = 100 + band3_title_font.getlength(band3_title) + 30
d.text((band3_sub_x, 1690), "以 JSON Deck 为中心的轻量生成与编辑闭环", font=get_font(22, False), fill=MUTED)
d.text((100, 1738),
       "原生 JS + contenteditable ｜ Python 标准库 HTTP + SSE ｜ DeepSeek API / 离线兜底 ｜ JSON Deck ｜ Reveal.js 5.1 CDN",
       font=get_font(18, False), fill=GRAY)

# top row
top_y, top_h = 1788, 150
# Web UI
card(100, top_y, 540, top_h, fill=WHITE, outline="#CED8E4", radius=18)
draw_left_block(100, top_y, 540, top_h, "浏览器 Web UI",
                "大纲树 · 画布 · 内容 / 样板 / 对话\n编辑入口：画布、对话、主题", tsize=25, bsize=17)

# HTTP server
card(760, top_y, 680, top_h, fill=NAVY, outline=NAVY, radius=18)
draw_left_block(760, top_y, 680, top_h, "Python 标准库 HTTP 服务",
                "REST API + SSE 生成流\n框架 → 逐页：全部 / 本节 / 此页\n线程化服务 · RLock 文件锁",
                tsize=25, bsize=17, tcolor=WHITE, bcolor="#DCE7F5")

# DeepSeek / offline
card(1560, top_y, 620, top_h, fill=ORANGE_LIGHT, outline=ORANGE_BORDER, radius=18)
draw_left_block(1560, top_y, 620, top_h, "DeepSeek API / 离线兜底",
                "OpenAI 兼容 · JSON 输出\n无 Key 或 DECK_MOCK=1 时使用内置内容",
                tsize=25, bsize=17)

# side note
card(2280, top_y, 830, top_h, fill=BLUE_LIGHT, outline=BLUE_BORDER, radius=18)
d.text((2304, top_y + 16), "路线特点", font=get_font(24, True), fill=INK)
draw_bullets(2304, top_y + 52, 780, [
    "固定流水线，不是 A2A / MCP / ADK",
    "JSON Deck 是唯一数据源",
    "重点：可编辑 + HTML 导出",
    "服务端仅标准库；无数据库与前端框架",
], size=17, gap=2)

# horizontal arrows top
arrow(644, 1858, 756, 1858, color="#8A9AAB", width=7, head=16, both=True)
d.text((700, 1822), "REST / SSE", font=get_font(14, True), fill=MUTED, anchor="mm")
arrow(1464, 1858, 1556, 1858, color="#8A9AAB", width=7, head=16, both=True)
d.text((1510, 1822), "JSON", font=get_font(14, True), fill=MUTED, anchor="mm")

# vertical arrow server -> data
arrow(1100, 1938, 1100, 1993, color="#8A9AAB", width=7, head=16)
d.text((1120, 1962), "读 / 写", font=get_font(15, True), fill=MUTED, anchor="lm")

# bottom row
bot_y, bot_h = 1995, 130
card(760, bot_y, 680, bot_h, fill=NAVY_2, outline=NAVY_2, radius=18)
draw_left_block(760, bot_y, 680, bot_h, "JSON Deck（decks/*.json）",
                "Slide IR 当前实现：章节 / 页面 / 版式 / 内容 / 主题令牌",
                tsize=23, bsize=16, tcolor=WHITE, bcolor="#DCE7F5")
card(1560, bot_y, 500, bot_h, fill=WHITE, outline="#CED8E4", radius=18)
draw_left_block(1560, bot_y, 500, bot_h, "deck_render.py", "读取同一份 deck", tsize=23, bsize=17)
card(2160, bot_y, 660, bot_h, fill=ORANGE_LIGHT, outline=ORANGE_BORDER, radius=18)
draw_left_block(2160, bot_y, 660, bot_h, "Reveal.js HTML", "导出文件，浏览器播放", tsize=23, bsize=17)

arrow(1440, 2060, 1556, 2060, color="#8A9AAB", width=7, head=16)
d.text((1500, 2028), "同一份 deck", font=get_font(14, True), fill=MUTED, anchor="mm")
arrow(2060, 2060, 2156, 2060, color="#8A9AAB", width=7, head=16)
d.text((2108, 2028), "渲染", font=get_font(14, True), fill=MUTED, anchor="mm")

# ---------------------------------------------------------------------------
# Conclusion strip + notes
# ---------------------------------------------------------------------------
d.rounded_rectangle([70, 2215, 3130, 2295], radius=22, fill=NAVY)
d.rounded_rectangle([70, 2215, 84, 2295], radius=7, fill=ACCENT)
label = "对比结论："
d.text((120, 2231), label, font=get_font(23, True), fill=ACCENT)
label_w = get_font(23, True).getlength(label)
d.text((120 + label_w, 2231),
       "通用 Agent 依赖工具循环；其他 PPTAgent 强化多智能体、沙箱渲染反馈或全栈平台；"
       "本项目以 JSON Deck 为中心，走轻量固定流水线，重点是编辑与 HTML 导出。",
       font=get_font(22, False), fill=WHITE)

d.text((100, 2320),
       "说明：其他 PPTAgent 为代表性技术路线的归纳，非穷尽；本项目按当前 Studio 主线展示。",
       font=get_font(18, False), fill=MUTED)
d.text((100, 2360),
       "旧版 RAG + ReAct + 自动配图生成管线仍保留在仓库，但不属于本图所示 Studio 主线。",
       font=get_font(18, False), fill=MUTED)

img.save(OUT, "PNG", optimize=True)
print(f"Saved {OUT} ({img.size[0]}x{img.size[1]})")
