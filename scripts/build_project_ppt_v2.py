# -*- coding: utf-8 -*-
"""Build the redesigned MajorAgent project deck (13 slides)."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "MajorAgent_项目简介_v2.pptx"
FIG = ROOT / "assets" / "figures"
SCREENSHOT = ROOT / "decks" / "ui_shot.png"

W, H = 13.333, 7.5
M = 0.62
CW = W - 2 * M
FONT = "Microsoft YaHei"

INK = "1B2A3A"
NAVY = "17324D"
NAVY_2 = "1F4E79"
BLUE = "2E86AB"
ACCENT = "E67E22"
WHITE = "FFFFFF"
BG_DARK = "0F172A"
PANEL_DARK = "16283F"
PANEL_LINE = "2B4664"
TEXT_LIGHT = "DCE7F5"
TEXT_DIM = "9FB3CC"
MUTED = "6B7A8C"
LIGHT = "F4F8FC"
LIGHT_BLUE = "EAF3FB"
LINE = "DDE6EF"
GREEN = "1C7C54"
GREEN_BG = "EEF7F1"
ORANGE_BG = "FFF4E8"

TOTAL_SLIDES = 13
FOOTER = "MajorAgent · 面向教学的实时可编辑演示文稿生成系统"

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value.lstrip("#"))


def style_run(run, size=None, bold=None, color=None, italic=None, font=FONT):
    f = run.font
    if size is not None:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if color is not None:
        f.color.rgb = rgb(color)
    if italic is not None:
        f.italic = italic
    f.name = font
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        node = rPr.find(qn(tag))
        if node is None:
            node = rPr.makeelement(qn(tag), {})
            rPr.append(node)
        node.set("typeface", font)


ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
ANCHOR = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}


def add_text(slide, x, y, w, h, paras, anchor="t", margins=(0, 0, 0, 0)):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = (
        Inches(v) for v in margins
    )
    tf.vertical_anchor = ANCHOR[anchor]
    for i, spec in enumerate(paras):
        if isinstance(spec, str):
            spec = {"text": spec}
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ALIGN[spec.get("align", "l")]
        if spec.get("line"):
            p.line_spacing = spec["line"]
        if spec.get("after") is not None:
            p.space_after = Pt(spec["after"])
        if spec.get("before") is not None:
            p.space_before = Pt(spec["before"])
        runs = spec.get("runs")
        if runs is None:
            runs = [{"text": spec.get("text", "")}]
        for rs in runs:
            run = p.add_run()
            run.text = rs.get("text", "")
            style_run(
                run,
                size=rs.get("size", spec.get("size", 12)),
                bold=rs.get("bold", spec.get("bold")),
                color=rs.get("color", spec.get("color", INK)),
                font=rs.get("font", spec.get("font", FONT)),
            )
    return tb


def box(slide, x, y, w, h, fill=None, line=None, line_w=0.75,
        rounded=False, radius=0.06):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h),
    )
    shape.shadow.inherit = False
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(fill)
    else:
        shape.fill.background()
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(line_w)
    else:
        shape.line.fill.background()
    if rounded:
        shape.adjustments[0] = radius
    return shape


def arrow_box(slide, x, y, w=0.30, h=0.26, color="A9BCD0"):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y),
                                   Inches(w), Inches(h))
    shape.shadow.inherit = False
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()
    return shape


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def footer(slide, page):
    box(slide, M, 7.02, CW, 0.008, LINE)
    add_text(slide, M, 7.10, 9.8, 0.24,
             [{"text": FOOTER, "size": 8.5, "color": MUTED}])
    add_text(slide, W - M - 1.2, 7.09, 1.2, 0.26,
             [{"text": f"{page:02d} / {TOTAL_SLIDES:02d}", "size": 8.5,
               "color": MUTED, "align": "r"}])


def content_slide(kicker, title):
    slide = prs.slides.add_slide(BLANK)
    box(slide, 0, 0, W, H, WHITE)
    box(slide, M, 0.50, 0.13, 0.13, ACCENT)
    add_text(slide, M + 0.24, 0.42, 11.0, 0.30,
             [{"text": kicker, "size": 10.5, "bold": True, "color": ACCENT}])
    add_text(slide, M - 0.02, 0.70, CW, 0.62,
             [{"text": title, "size": 26, "bold": True, "color": INK}])
    box(slide, M, 1.43, 0.95, 0.055, ACCENT)
    box(slide, M, 1.452, CW, 0.008, LINE)
    footer(slide, len(prs.slides))
    return slide


def add_picture(slide, path, x, y, w):
    from PIL import Image
    with Image.open(path) as im:
        ratio = im.height / im.width
    h = w * ratio
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))
    return y + h


def set_cell(cell, text, size, bold=False, color=INK, fill=WHITE, align="l"):
    cell.margin_left = Inches(0.09)
    cell.margin_right = Inches(0.08)
    cell.margin_top = Inches(0.035)
    cell.margin_bottom = Inches(0.035)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(fill)
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = ALIGN[align]
    p.line_spacing = 1.12
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    run = p.add_run()
    run.text = text
    style_run(run, size=size, bold=bold, color=color)


def add_table(slide, x, y, width, rows, col_widths, row_heights,
              header_size=9.6, body_size=8.8, accent_col=None):
    table = slide.shapes.add_table(
        len(rows), len(col_widths), Inches(x), Inches(y),
        Inches(width), Inches(sum(row_heights)),
    ).table
    table.first_row = False
    table.horz_banding = False
    for i, w in enumerate(col_widths):
        table.columns[i].width = Inches(w)
    for i, h in enumerate(row_heights):
        table.rows[i].height = Inches(h)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            if r == 0:
                fill = ACCENT if (accent_col is not None and c == accent_col) else NAVY
                color = WHITE
                size = header_size
                bold = True
                align = "l" if c == 0 else "c"
            else:
                if accent_col is not None and c == accent_col:
                    fill = ORANGE_BG
                    bold = True
                else:
                    fill = LIGHT if r % 2 == 1 else WHITE
                    bold = (c == 0)
                color = INK
                size = body_size
                align = "l"
            set_cell(table.cell(r, c), value, size=size, bold=bold,
                     color=color, fill=fill, align=align)
    return table


# ----------------------------------------------------------------------------
# Slide 1 - Cover
# ----------------------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, W, H, BG_DARK)
box(s, 0.78, 0.70, 0.46, 0.46, ACCENT, rounded=True, radius=0.22)
add_text(s, 0.78, 0.70, 0.46, 0.46,
         [{"text": "M", "size": 18, "bold": True, "color": WHITE, "align": "c"}], anchor="m")
add_text(s, 1.38, 0.72, 6.0, 0.24,
         [{"text": "MAJORAGENT", "size": 12, "bold": True, "color": WHITE}])
add_text(s, 1.38, 0.97, 6.0, 0.22,
         [{"text": "PROJECT OVERVIEW", "size": 9.5, "color": TEXT_DIM}])
add_text(s, 0.80, 2.00, 7.4, 0.30,
         [{"text": "创新实践III", "size": 13.5, "bold": True, "color": ACCENT}])
add_text(s, 0.74, 2.32, 8.0, 1.0,
         [{"text": "MajorAgent", "size": 58, "bold": True, "color": WHITE}])
add_text(s, 0.80, 3.38, 7.8, 0.55,
         [{"text": "面向教学的实时可编辑演示文稿生成系统", "size": 24, "color": TEXT_LIGHT}])
box(s, 0.80, 4.18, 1.25, 0.065, ACCENT)
add_text(s, 0.80, 4.44, 7.4, 0.66,
         [{"text": "把“一次性生成”做成“生成—编辑—导出”的闭环", "size": 17, "color": TEXT_DIM}])
add_text(s, 0.80, 6.42, 8.4, 0.30,
         [{"text": "汇报人：王厚哲 鲁玟淘粲　｜　指导教师：郝祁　｜　2026 年 12 月",
           "size": 12, "color": "8FA6C2"}])

box(s, 8.62, 1.55, 4.02, 4.55, PANEL_DARK, line=PANEL_LINE, rounded=True, radius=0.06)
add_text(s, 8.98, 1.80, 3.3, 0.28,
         [{"text": "从生成到可交付", "size": 12, "bold": True, "color": ACCENT}])
cover_rows = [
    ("01", "先出框架", "标题、章节、页面清单"),
    ("02", "逐页生成", "内容逐页生成，进度可见"),
    ("03", "随时修改", "直接操作 · 一句话改页"),
]
for i, (num, head, sub) in enumerate(cover_rows):
    ry = 2.28 + i * 1.10
    box(s, 8.98, ry, 0.52, 0.52, NAVY_2, rounded=True, radius=0.24)
    add_text(s, 8.98, ry, 0.52, 0.52,
             [{"text": num, "size": 11.5, "bold": True, "color": WHITE, "align": "c"}], anchor="m")
    add_text(s, 9.72, ry - 0.05, 2.7, 0.32,
             [{"text": head, "size": 15.5, "bold": True, "color": WHITE}])
    add_text(s, 9.72, ry + 0.31, 2.7, 0.30,
             [{"text": sub, "size": 10.5, "color": TEXT_DIM}])
add_text(s, 8.98, 5.60, 3.35, 0.24,
         [{"text": "生成　·　编辑　·　导出", "size": 10, "color": "6F87A3"}])
add_notes(s, "开场：这是创新实践III的汇报。MajorAgent 是一个面向教学的演示文稿生成与编辑系统。"
             "今天按六个部分介绍：项目背景、设计思路、技术栈对比、实现功能、运行方式和总结。")

# ----------------------------------------------------------------------------
# Slide 2 - Contents
# ----------------------------------------------------------------------------
s = content_slide("CONTENTS", "汇报大纲")
items = [
    ("01", "项目背景", "传统人工流程 · 市场 Agent 路径对比"),
    ("02", "设计思路", "一条主线 · 用户流程"),
    ("03", "技术栈运用", "代表工作 · 技术要点 · 性能"),
    ("04", "实现功能", "分级生成 · 三通道编辑 · 主题样板"),
    ("05", "运行方式", "系统实现 · 启动方式"),
    ("06", "总结", "已完成内容与当前形态"),
]
for i, (num, head, desc) in enumerate(items):
    col, row = i % 2, i // 2
    x = 0.62 + col * 6.20
    y = 1.92 + row * 1.50
    box(s, x, y, 5.89, 1.26, LIGHT, line="E5EDF5", rounded=True, radius=0.07)
    add_text(s, x + 0.22, y + 0.20, 1.05, 0.80,
             [{"text": num, "size": 30, "bold": True, "color": ACCENT}])
    add_text(s, x + 1.18, y + 0.26, 4.4, 0.36,
             [{"text": head, "size": 17, "bold": True, "color": INK}])
    add_text(s, x + 1.18, y + 0.68, 4.5, 0.30,
             [{"text": desc, "size": 10.5, "color": MUTED}])
add_notes(s, "本次汇报按六部分展开。项目背景部分用图画对比传统人工流程、市场 Agent 路径和本项目路径；"
             "设计思路部分将一条主线和用户流程合并；之后进行技术栈对比，再介绍实现功能与运行方式。")

# ----------------------------------------------------------------------------
# Slide 3 - Traditional manual workflow
# ----------------------------------------------------------------------------
s = content_slide("01 / 项目背景", "传统人工流程")
add_picture(s, FIG / "manual_flow.png", 0.62, 1.86, 12.09)
add_notes(s, "传统制作流程中，人直接操作软件完成每一步：选题、查资料、写大纲、逐页写内容、"
             "模板排版配图、校对修改和导出。图中橙色对应人的工作，蓝色对应软件层；"
             "上下双向箭头表示人在每一步直接使用软件，逐页反复修改。这里没有 Agent 自动编排。")

# ----------------------------------------------------------------------------
# Slide 4 - Agent path comparison
# ----------------------------------------------------------------------------
s = content_slide("01 / 项目背景", "PPT Agent 路径对比")
add_picture(s, FIG / "agent_paths.png", 0.62, 1.86, 12.09)
add_notes(s, "市场部分 Agent 的常见路径有两类：单次生成，以及多智能体 / 渲染反馈。"
             "本项目路径在生成框架后加入用户确认，在逐页生成后进入用户编辑，"
             "并用 JSON Deck 贯穿生成、编辑和导出。图中橙色标出用户参与的额外路径；"
             "本页不写优点，靠路径和反馈回路呈现差异。")

# ----------------------------------------------------------------------------
# Slide 5 - Mainline + user flow
# ----------------------------------------------------------------------------
s = content_slide("02 / 设计思路", "一条主线：Slide IR 与用户流程")
add_picture(s, FIG / "mainline_flow.png", 0.62, 1.86, 5.50)
box(s, 6.22, 1.82, 6.49, 4.95, LIGHT, line="E1EAF3", rounded=True, radius=0.04)
text_paras = [
    {"text": "一条主线", "size": 15.5, "bold": True, "color": ACCENT, "after": 5},
    {"text": "JSON Deck 是 Slide IR 的当前实现：每份演示文稿一个 decks/<id>.json。"
             "Deck 保存标题、章节、页面和主题令牌；Slide 保存标题、版式、content、备注与状态。"
             "生成、编辑、主题与导出共用这一份数据。",
     "size": 10.6, "color": INK, "line": 1.34, "after": 8},
    {"text": "用户流程", "size": 15.5, "bold": True, "color": BLUE, "after": 5},
    {"runs": [
        {"text": "① 新建：", "size": 10.5, "bold": True, "color": INK},
        {"text": "输入主题与要求，选择 4 / 5 / 6 节和初始样板。", "size": 10.5, "color": MUTED},
    ], "line": 1.3, "after": 5},
    {"runs": [
        {"text": "② 生成框架：", "size": 10.5, "bold": True, "color": INK},
        {"text": "先返回标题、章节与页面标题，正文留空。", "size": 10.5, "color": MUTED},
    ], "line": 1.3, "after": 5},
    {"runs": [
        {"text": "③ 逐页生成：", "size": 10.5, "bold": True, "color": INK},
        {"text": "按“生成全部 / 本节 / 生成此页”触发，结果经 SSE 逐页回传。", "size": 10.5, "color": MUTED},
    ], "line": 1.3, "after": 5},
    {"runs": [
        {"text": "④ 编辑：", "size": 10.5, "bold": True, "color": INK},
        {"text": "画布直接改字，右侧改标题、版式、备注；对话面板一句话改当前页；样板页签切换主题。",
         "size": 10.5, "color": MUTED},
    ], "line": 1.3, "after": 5},
    {"runs": [
        {"text": "⑤ 导出：", "size": 10.5, "bold": True, "color": INK},
        {"text": "点击“导出 HTML”，下载 Reveal.js 演示文件。", "size": 10.5, "color": MUTED},
    ], "line": 1.3, "after": 12},
    {"text": "保存流程：用户操作 → 前端更新 → 保存接口 → 字段归一化 → 写入 JSON → 刷新 / 导出。",
     "size": 9.6, "color": MUTED, "line": 1.25},
]
add_text(s, 6.47, 1.93, 6.02, 4.70, text_paras)
add_notes(s, "这一页把“一条主线”和“用户流程”合并。左边图片是一条主线：JSON Deck 位于右侧，"
             "五个用户步骤对同一份 JSON Deck 读写。右边文字说明：JSON Deck 是 Slide IR 当前实现，"
             "每份演示文稿一个 decks/<id>.json，集中保存部署、内容与主题；"
             "用户流程依次是新建、生成框架、逐页生成、编辑、导出。")

# ----------------------------------------------------------------------------
# Slide 6 - Tech route comparison table
# ----------------------------------------------------------------------------
s = content_slide("03 / 技术栈运用", "技术路线对比")
tech_rows = [
    ["技术路线", "代表工作", "技术要点", "性能 / 公开结果"],
    ["多智能体协议", "MultiAgentPPT",
     "A2A + MCP + ADK；并行 Research；Write / Check 循环；FastAPI + Next.js + PostgreSQL",
     "多 Agent 并行与流式；python-pptx 输出 PPTX；无统一学术基准"],
    ["沙箱 + 渲染反馈", "PPTAgent / DeepPresenter",
     "Docker 沙箱；MCP；Playwright / Chromium；Node html2pptx；自研模型",
     "PPTEval 三维优于基线；PPTX；支持单卡 / Mac 本地部署"],
    ["研究型代码生成", "AutoPresent / SlideCoder",
     "LLM 生成可执行页代码；自修正；VLM + 颜色分割 + 分层 RAG",
     "AutoPresent：SlidesBench 上程序化优于图像生成；SlideCoder：最多领先 40.5 分"],
    ["全栈 Web 平台", "LandPPT / Presentation AI",
     "FastAPI + LangChain + Ollama；Next.js + Prisma + AI SDK",
     "模板 / 多模型 / 在线编辑；导出 PPTX / PDF / HTML；PPTX 导出部分支持"],
    ["视觉反馈多智能体", "Paper2Poster",
     "Python + CAMEL-AI 多 Agent；PDF 解析 + VLM 反馈",
     "图表相关性、视觉相似度、信息量优于基线；输出 poster.pptx"],
]
add_table(s, 0.62, 1.88, 12.09, tech_rows,
          col_widths=[1.62, 2.05, 4.35, 4.07],
          row_heights=[0.42, 0.84, 0.84, 0.84, 0.84, 0.84],
          header_size=9.8, body_size=8.7)
add_text(s, 0.62, 6.52, 12.05, 0.26,
         [{"text": "资料：各项目论文 / README；任务与指标不同，性能结果不宜直接横比。",
           "size": 9.0, "color": MUTED}])
add_notes(s, "表中其他工作的技术路线与结果来自公开资料："
             "MultiAgentPPT（A2A + MCP + ADK，多智能体并行）；"
             "PPTAgent / DeepPresenter（Docker 沙箱、渲染反馈、html2pptx）；"
             "AutoPresent（CVPR 2025，SlidesBench）与 SlideCoder（EMNLP 2025，最多领先 40.5 分）；"
             "Paper2Poster（NeurIPS 2025，多智能体 + 视觉反馈）；LandPPT 与 Presentation AI（全栈平台）。"
             "性能指标口径不同，不能直接横比。")

# ----------------------------------------------------------------------------
# Slide 7 - Our advantages and innovations
# ----------------------------------------------------------------------------
s = content_slide("03 / 技术栈运用", "优势与创新")
add_text(s, 0.62, 1.82, 12.04, 0.30,
         [{"runs": [
             {"text": "本项目技术栈：", "size": 10.2, "bold": True, "color": ACCENT},
             {"text": "DeepSeek API · Python 标准库 HTTP + SSE · 原生 JS · JSON Deck · Reveal.js 5.1 · 离线兜底",
              "size": 10.2, "color": MUTED},
         ]}])
compare_rows = [
    ["维度", "其他路线", "本项目（优势）"],
    ["依赖", "多智能体 / 沙箱 / 全栈平台；容器、数据库常见", "Python 标准库 + 原生 JS；无数据库"],
    ["数据", "代码 / HTML / 表格数据", "JSON Deck 单一数据源"],
    ["用户参与", "主要出现在输入 / 输出", "框架确认、逐页生成、编辑回路"],
    ["输出", "以 PPTX 为主", "Reveal.js HTML"],
]
add_table(s, 0.62, 2.18, 12.09, compare_rows,
          col_widths=[1.35, 4.45, 6.29],
          row_heights=[0.42, 0.53, 0.53, 0.53, 0.53],
          header_size=9.8, body_size=9.2, accent_col=2)
add_text(s, 0.62, 4.83, 4.0, 0.28,
         [{"text": "创新点", "size": 14.5, "bold": True, "color": INK}])
innov = [
    ("01", "JSON Deck", "生成、编辑、主题与导出共用一份数据"),
    ("02", "框架先行", "先确认标题、章节和页面标题，再逐页生成"),
    ("03", "三通道编辑", "直接操作、对话改页、主题样板"),
    ("04", "轻量落地", "标准库 + 原生 JS + 离线兜底"),
]
for i, (num, head, body) in enumerate(innov):
    x = 0.62 + i * 3.07
    box(s, x, 5.18, 2.86, 1.58, LIGHT, line="E1EAF3", rounded=True, radius=0.06)
    add_text(s, x + 0.22, 5.32, 0.55, 0.34,
             [{"text": num, "size": 15, "bold": True, "color": ACCENT}])
    add_text(s, x + 0.72, 5.34, 1.98, 0.32,
             [{"text": head, "size": 13, "bold": True, "color": INK}])
    add_text(s, x + 0.22, 5.79, 2.45, 0.72,
             [{"text": body, "size": 9.6, "color": MUTED, "line": 1.25}])
add_notes(s, "这一页明确本项目的优势与创新。对比表概括了依赖、数据、用户参与和输出四个维度；"
             "创新点包括：JSON Deck 作为统一数据源；框架先行、逐页生成；三通道编辑；轻量落地与离线兜底。"
             "本项目当前是可运行原型，尚未进行统一基准评测；这里展示的是技术路径和工程形态上的差异。")

# ----------------------------------------------------------------------------
# Slide 8 - Hierarchical generation
# ----------------------------------------------------------------------------
s = content_slide("04 / 实现功能 · 生成", "分级生成")
stages = [
    ("阶段一", "框架生成", "标题 / 章节 / 页面", "先生成标题、章节与页面标题，正文留空。"),
    ("阶段二", "页级生成", "每次 1 页", "一次生成一页：标题、版式、内容与备注。"),
    ("阶段三", "流式保存", "SSE 事件流", "逐页推送结果；前端更新进度并展示新页面。"),
]
for i, (tag, head, budget, body) in enumerate(stages):
    x = 0.62 + i * 4.15
    box(s, x, 1.92, 3.80, 2.10, WHITE, line="E1EAF3", rounded=True, radius=0.06)
    add_text(s, x + 0.24, 2.06, 3.3, 0.22,
             [{"text": tag, "size": 9, "bold": True, "color": ACCENT}])
    add_text(s, x + 0.24, 2.34, 3.3, 0.38,
             [{"text": head, "size": 17, "bold": True, "color": INK}])
    box(s, x + 0.24, 2.80, 2.25, 0.36, ORANGE_BG, rounded=True, radius=0.30)
    add_text(s, x + 0.24, 2.80, 2.25, 0.36,
             [{"text": budget, "size": 10, "bold": True, "color": "A5560E", "align": "c"}], anchor="m")
    add_text(s, x + 0.24, 3.29, 3.30, 0.50,
             [{"text": body, "size": 10.5, "color": MUTED, "line": 1.3}])
for ax in (4.47, 8.62):
    arrow_box(s, ax, 2.83, 0.30, 0.28)

box(s, 0.62, 4.34, 6.35, 2.20, LIGHT, line="E1EAF3", rounded=True, radius=0.06)
add_text(s, 0.88, 4.48, 5.8, 0.32, [{"text": "生成入口", "size": 14, "bold": True, "color": INK}])
sched = [
    ("生成全部", "只补未完成页"),
    ("本节", "生成该章节未完成页"),
    ("生成此页", "对选中页单独生成"),
    ("离线", "无 Key 或 DECK_MOCK=1"),
]
for i, (head, body) in enumerate(sched):
    col, row = i % 2, i // 2
    x = 0.88 + col * 3.02
    y = 4.96 + row * 0.70
    add_text(s, x, y, 0.12, 0.24, [{"text": "•", "size": 13, "bold": True, "color": ACCENT}])
    add_text(s, x + 0.18, y - 0.01, 2.75, 0.56,
             [{"runs": [
                 {"text": head + "  ", "size": 10.5, "bold": True, "color": INK},
                 {"text": body, "size": 9.5, "color": MUTED},
             ], "line": 1.2}])

box(s, 7.18, 4.34, 5.53, 2.20, NAVY, rounded=True, radius=0.06)
add_text(s, 7.46, 4.48, 4.9, 0.32, [{"text": "当前实现", "size": 12, "bold": True, "color": ACCENT}])
stats = [("3 种", "生成粒度"), ("9 种", "内置版式"), ("1 份", "每份一个 JSON")]
for i, (num, label) in enumerate(stats):
    x = 7.46 + i * 1.74
    add_text(s, x, 5.02, 1.66, 0.52,
             [{"text": num, "size": 25, "bold": True, "color": WHITE}])
    add_text(s, x, 5.62, 1.58, 0.48,
             [{"text": label, "size": 9.5, "color": "B9CCE0", "line": 1.15}])
add_notes(s, "生成分三个阶段：框架生成、页级生成、流式保存。"
             "生成入口有生成全部、本节、生成此页；生成全部与本节只补未完成页。"
             "SSE 传输是页级结果，不是逐字输出；离线时使用 DECK_MOCK=1 或内置内容。"
             "9 种内置版式中，图文版式当前为配图占位，不读取真实图片。")

# ----------------------------------------------------------------------------
# Slide 9 - Three editing channels
# ----------------------------------------------------------------------------
s = content_slide("04 / 实现功能 · 编辑", "三通道编辑")
channels = [
    ("通道一 · 默认", "直接操作", [
        "画布双击文本，失焦保存",
        "右侧改标题 / 版式 / 备注，增删要点",
        "页面增删排序；撤销 30 步",
    ]),
    ("通道二 · 默认", "对话改页", [
        "选中页，在对话面板输入指令",
        "模型返回整页 JSON 并保存",
        "离线规则兜底；深色 / 浅色主题",
    ]),
    ("通道三 · 全局", "主题样板", [
        "6 套内置主题一键切换",
        "风格描述生成自定义主题",
        "内置主题 3 页样板预览",
    ]),
]
for i, (tag, head, bullets) in enumerate(channels):
    x = 0.62 + i * 4.11
    box(s, x, 1.92, 3.86, 2.55, WHITE, line="E1EAF3", rounded=True, radius=0.06)
    add_text(s, x + 0.24, 2.06, 3.2, 0.22, [{"text": tag, "size": 9, "bold": True, "color": ACCENT}])
    add_text(s, x + 0.24, 2.34, 3.2, 0.38, [{"text": head, "size": 17, "bold": True, "color": INK}])
    paras = [{"text": "•  " + b, "size": 10.3, "color": MUTED, "line": 1.35, "after": 8} for b in bullets]
    add_text(s, x + 0.24, 2.86, 3.38, 1.50, paras)

add_text(s, 0.62, 4.75, 6.0, 0.28,
         [{"text": "一次修改的保存流程", "size": 13, "bold": True, "color": INK}])
flow = ["用户操作", "前端更新", "保存接口", "字段归一化", "写入 JSON", "刷新 / 导出"]
fw, fgap = 1.68, 0.28
for i, label in enumerate(flow):
    x = 0.62 + i * (fw + fgap)
    fill = NAVY if i == len(flow) - 1 else LIGHT_BLUE
    color = WHITE if i == len(flow) - 1 else INK
    box(s, x, 5.18, fw, 0.74, fill, rounded=True, radius=0.22)
    add_text(s, x, 5.18, fw, 0.74,
             [{"text": label, "size": 10, "bold": True, "color": color, "align": "c"}], anchor="m")
    if i < len(flow) - 1:
        add_text(s, x + fw, 5.18, fgap, 0.74,
                 [{"text": "→", "size": 13, "bold": True, "color": ACCENT, "align": "c"}], anchor="m")
add_notes(s, "三类编辑入口：直接操作、对话改页、主题样板。直接操作包括画布双击、右侧表单、页面增删排序和最多 30 步撤销；"
             "对话改页只改当前页，模型返回整页 JSON 并保存，离线时由规则兜底；"
             "主题样板提供 6 套内置主题、风格描述生成和 3 页预览。编辑直接写入 JSON；撤销为前端快照，刷新后清空。")

# ----------------------------------------------------------------------------
# Slide 10 - Themes and templates
# ----------------------------------------------------------------------------
s = content_slide("04 / 实现功能 · 主题", "主题与样板")
themes = [
    ("简约白", "#ffffff", "#1b2a3a", "#1f4e79", "#e67e22", "#6b7a8c", "白底 · 深蓝主色"),
    ("深色科技", "#0f172a", "#e5edf7", "#38bdf8", "#f59e0b", "#94a3b8", "深色底 · 亮蓝强调"),
    ("清爽蓝", "#f7fbff", "#17324d", "#2e86ab", "#e67e22", "#5b6b7c", "浅蓝底 · 蓝色主色"),
    ("学术米", "#fbf7ef", "#2b2b2b", "#8a5a2b", "#c0392b", "#6b6257", "米色底 · 棕色主色"),
    ("衬线学术", "#ffffff", "#222222", "#1f3a5f", "#a23b2a", "#666666", "白底 · 衬线字体"),
    ("森林绿", "#f4faf6", "#14352a", "#1c7c54", "#d98e04", "#5b6b62", "浅绿底 · 绿色主色"),
]
for i, (name, bg, fg, primary, accent, muted, desc) in enumerate(themes):
    col, row = i % 3, i // 3
    x = 0.62 + col * 2.44
    y = 1.90 + row * 1.62
    box(s, x, y, 2.26, 1.46, bg, line=primary, rounded=True, radius=0.07, line_w=1.0)
    add_text(s, x + 0.18, y + 0.14, 1.95, 0.32,
             [{"text": name, "size": 13, "bold": True, "color": primary}])
    # color swatches
    swatch_colors = [primary, accent, fg, muted]
    for j, colr in enumerate(swatch_colors):
        box(s, x + 0.18 + j * 0.42, y + 0.56, 0.32, 0.17, colr, rounded=True, radius=0.25)
    add_text(s, x + 0.18, y + 0.88, 1.95, 0.42,
             [{"text": desc, "size": 9.2, "color": muted}])

box(s, 8.05, 1.90, 4.66, 3.05, NAVY, rounded=True, radius=0.06)
add_text(s, 8.32, 2.05, 4.1, 0.30,
         [{"text": "风格描述 → 生成主题", "size": 12, "bold": True, "color": ACCENT}])
box(s, 8.32, 2.47, 4.08, 0.56, "243D5B", rounded=True, radius=0.12)
add_text(s, 8.46, 2.47, 3.85, 0.56,
         [{"text": "“深色科技风，蓝色强调”", "size": 10.5, "color": WHITE}], anchor="m")
add_text(s, 8.32, 3.24, 4.0, 0.34,
         [{"text": "→ 主题名 · 5 个色值 · 字体", "size": 10.5, "color": TEXT_LIGHT}])
add_text(s, 8.32, 3.66, 4.0, 0.34,
         [{"text": "→ 写入 deck.tokens", "size": 10.5, "color": TEXT_LIGHT}])
add_text(s, 8.32, 4.35, 4.0, 0.30,
         [{"text": "模型不可用时按关键词回退", "size": 8.8, "color": "7E96B2"}])

box(s, 0.62, 5.25, 12.09, 0.82, ORANGE_BG, rounded=True, radius=0.10)
add_text(s, 0.90, 5.25, 11.5, 0.82,
         [{"text": "内置主题：3 页样板预览 → 套用；主题只改变配色、字体与页面样式，不修改页面内容。",
           "size": 11, "color": "7A4310"}], anchor="m")
add_notes(s, "当前主题能力：6 套内置主题；输入风格描述生成主题；内置主题提供 3 页样板预览。"
             "模型返回主题名、5 个色值与字体，色值按 #RRGGBB 校验；"
             "模型不可用时按关键词匹配内置主题。主题写入 deck.tokens，画布与导出共用。")

# ----------------------------------------------------------------------------
# Slide 11 - System implementation
# ----------------------------------------------------------------------------
s = content_slide("05 / 运行方式", "系统实现")
box(s, 0.56, 1.83, 6.47, 4.45, WHITE, line="E1EAF3", rounded=True, radius=0.03)
s.shapes.add_picture(str(SCREENSHOT), Inches(0.62), Inches(1.88), width=Inches(6.35), height=Inches(4.366))
add_text(s, 0.62, 6.34, 6.35, 0.26,
         [{"text": "MajorAgent Studio：大纲树 · 画布 · 内容 / 样板 / 对话",
           "size": 9.5, "color": MUTED}])

impl = [
    ("交互", "浏览器 Web UI", "大纲树 / 画布 / 内容·样板·对话", BLUE),
    ("服务", "Python 标准库 HTTP + SSE", "线程化服务 / RLock；逐页推送", NAVY_2),
    ("能力", "DeepSeek API / 离线", "OpenAI 兼容 JSON；无 Key 回退", ACCENT),
    ("数据 / 输出", "JSON Deck → Reveal.js HTML", "decks/*.json；9 版式；6 主题", GREEN),
]
for i, (label, title, sub, color) in enumerate(impl):
    y = 1.88 + i * 1.12
    box(s, 7.22, y, 5.50, 1.00, WHITE, line="E1EAF3", rounded=True, radius=0.05)
    box(s, 7.22, y, 0.08, 1.00, color)
    add_text(s, 7.46, y + 0.12, 1.0, 0.24,
             [{"text": label, "size": 8.8, "bold": True, "color": color}])
    add_text(s, 7.46, y + 0.36, 4.95, 0.30,
             [{"text": title, "size": 12.8, "bold": True, "color": INK}])
    add_text(s, 7.46, y + 0.69, 4.95, 0.24,
             [{"text": sub, "size": 9.2, "color": MUTED}])
add_notes(s, "系统实现与原始架构合并展示：左侧是当前 Studio 界面，右侧是四层实现要点。"
             "浏览器 UI 使用原生 HTML/CSS/JS；服务端是 Python 标准库 HTTP + SSE；"
             "能力层调用 DeepSeek JSON 或离线兜底；数据以 decks/*.json 保存，再由 deck_render.py 输出 Reveal.js HTML。"
             "当前共 9 种版式、6 套主题。")

# ----------------------------------------------------------------------------
# Slide 12 - Run
# ----------------------------------------------------------------------------
s = content_slide("05 / 运行方式", "运行方式")
box(s, 0.62, 1.90, 6.10, 4.20, NAVY, rounded=True, radius=0.06)
add_text(s, 0.92, 2.04, 5.2, 0.28, [{"text": "启动命令", "size": 12, "bold": True, "color": ACCENT}])
add_text(s, 0.92, 2.28, 5.3, 0.24,
         [{"text": "PowerShell（项目根目录）", "size": 9, "color": "8FA6C2", "font": "Microsoft YaHei"}])
code_lines = [
    ("# 启动（默认连接 DeepSeek）", "comment"),
    ("python src/webapp.py", "cmd"),
    ("", "blank"),
    ("# 或使用启动脚本", "comment"),
    (".\\run_webui.ps1", "cmd"),
    ("", "blank"),
    ("# 离线演示", "comment"),
    ("$env:DECK_MOCK=\"1\"", "cmd"),
    ("python src/webapp.py", "cmd"),
    ("", "blank"),
    ("# 浏览器打开", "comment"),
    ("http://127.0.0.1:7861", "url"),
]
paras = []
for text, kind in code_lines:
    if kind == "comment":
        paras.append({"text": text, "size": 10.2, "color": "8FA6C2", "line": 1.22, "font": "Microsoft YaHei"})
    elif kind == "blank":
        paras.append({"text": " ", "size": 5, "color": TEXT_LIGHT, "line": 1.0, "font": "Consolas"})
    elif kind == "url":
        paras.append({"text": text, "size": 11.5, "color": "7FD3F7", "line": 1.22, "font": "Consolas", "bold": True})
    else:
        paras.append({"text": text, "size": 11.5, "color": WHITE, "line": 1.22, "font": "Consolas"})
add_text(s, 0.92, 2.58, 5.55, 3.35, paras)

run_cards = [
    ("环境", "Python 3.9+", "Studio 只用标准库，不需要第三方包。"),
    ("配置", ".env", "设置 DEEPSEEK_API_KEY；未配置时自动离线。"),
    ("端口", "7861", "默认 127.0.0.1；可用 DECK_PORT / DECK_HOST 修改。"),
    ("数据", "decks/*.json", "每份演示文稿一个文件；首次启动复制示例。"),
]
for i, (label, highlight, body) in enumerate(run_cards):
    col, row = i % 2, i // 2
    x = 7.00 + col * 2.93
    y = 1.90 + row * 2.05
    box(s, x, y, 2.78, 1.85, LIGHT, line="E1EAF3", rounded=True, radius=0.06)
    add_text(s, x + 0.22, y + 0.16, 2.2, 0.22,
             [{"text": label, "size": 10, "bold": True, "color": ACCENT}])
    add_text(s, x + 0.22, y + 0.47, 2.35, 0.36,
             [{"text": highlight, "size": 16.5, "bold": True, "color": INK}])
    add_text(s, x + 0.22, y + 0.94, 2.35, 0.78,
             [{"text": body, "size": 9.8, "color": MUTED, "line": 1.3}])
add_notes(s, "运行方式：在项目根目录的 PowerShell 里执行 python src/webapp.py，或运行 run_webui.ps1，"
             "然后浏览器打开 http://127.0.0.1:7861。默认读取 .env 里的 DEEPSEEK_API_KEY；没有配置时自动使用离线内容。"
             "端口用 DECK_PORT 修改。首次启动且 decks 目录为空时会复制示例 deck；之后默认加载最近修改的一份。")

# ----------------------------------------------------------------------------
# Slide 13 - Summary
# ----------------------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, W, H, BG_DARK)
box(s, 0.78, 0.56, 0.13, 0.13, ACCENT)
add_text(s, 1.00, 0.46, 8.0, 0.28,
         [{"text": "06 / 总结", "size": 10.5, "bold": True, "color": ACCENT}])
add_text(s, 0.76, 0.76, 11.8, 0.66,
         [{"text": "总结", "size": 30, "bold": True, "color": WHITE}])
box(s, 0.78, 1.50, 1.10, 0.06, ACCENT)

summary_cards = [
    ("已实现", [
        "可运行的 Web 原型",
        "生成 → 编辑 → 导出 HTML",
        "覆盖新建、生成、编辑与主题",
    ]),
    ("技术主线", [
        "JSON Deck 统一数据",
        "Python 标准库 + 原生 JS",
        "DeepSeek API / 离线",
    ]),
    ("使用方式", [
        "本地启动，浏览器访问",
        "选中页可直接编辑或一句话修改",
        "顶部一键导出 HTML",
    ]),
]
for i, (head, lines) in enumerate(summary_cards):
    x = 0.78 + i * 3.86
    box(s, x, 1.92, 3.60, 2.95, PANEL_DARK, line=PANEL_LINE, rounded=True, radius=0.06)
    add_text(s, x + 0.26, 2.10, 3.0, 0.40,
             [{"text": head, "size": 20, "bold": True, "color": ACCENT}])
    box(s, x + 0.26, 2.58, 0.60, 0.035, ACCENT)
    paras = [{"text": line, "size": 11.3, "color": TEXT_LIGHT, "line": 1.35, "after": 10}
             for line in lines]
    add_text(s, x + 0.26, 2.76, 3.08, 1.95, paras)

add_text(s, 0.78, 5.24, 11.8, 0.62,
         [{"text": "谢谢！敬请批评指正", "size": 30, "bold": True, "color": WHITE, "align": "c"}])
add_text(s, 0.78, 5.90, 11.8, 0.30,
         [{"text": "MajorAgent · 面向教学的实时可编辑演示文稿生成系统",
           "size": 12, "color": TEXT_DIM, "align": "c"}])
add_text(s, W - M - 1.2, 7.09, 1.2, 0.26,
         [{"text": f"{TOTAL_SLIDES:02d} / {TOTAL_SLIDES:02d}", "size": 8.5,
           "color": "5B6B80", "align": "r"}])
add_notes(s, "总结：本项目面向教学场景，以 JSON Deck 为统一数据主线，"
             "采用 Python 标准库 + 原生 JS 的轻量实现，形成生成、编辑、主题与 HTML 导出的可运行原型。"
             "以上是本次汇报的全部内容，谢谢。")

prs.core_properties.title = "MajorAgent 项目简介"
prs.core_properties.subject = "面向教学的实时可编辑演示文稿生成系统"
prs.core_properties.author = "王厚哲"
prs.save(str(OUT))
print(f"Saved {OUT} ({len(prs.slides)} slides)")
