# -*- coding: utf-8 -*-
"""Build the MajorAgent project report deck (16:9, implemented features only)."""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ----------------------------------------------------------------------------
# Design tokens
# ----------------------------------------------------------------------------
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
RED = "C0392B"
AMBER = "B9770E"

TOTAL_SLIDES = 14
FOOTER = "MajorAgent · 面向非专业用户的实时可编辑演示文稿生成系统"

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value)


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


def box(
    slide,
    x,
    y,
    w,
    h,
    fill=None,
    line=None,
    line_w=0.75,
    rounded=False,
    radius=0.06,
):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
        Inches(x),
        Inches(y),
        Inches(w),
        Inches(h),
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
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.shadow.inherit = False
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()
    return shape


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def footer(slide, page):
    box(slide, M, 7.02, CW, 0.008, LINE)
    add_text(
        slide, M, 7.10, 9.8, 0.24,
        [{"text": FOOTER, "size": 8.5, "color": MUTED}],
    )
    add_text(
        slide, W - M - 1.2, 7.09, 1.2, 0.26,
        [{"text": f"{page:02d} / {TOTAL_SLIDES:02d}", "size": 8.5, "color": MUTED, "align": "r"}],
    )


def content_slide(kicker, title):
    slide = prs.slides.add_slide(BLANK)
    box(slide, 0, 0, W, H, WHITE)
    box(slide, M, 0.50, 0.13, 0.13, ACCENT)
    add_text(
        slide, M + 0.24, 0.42, 11.0, 0.30,
        [{"text": kicker, "size": 10.5, "bold": True, "color": ACCENT}],
    )
    add_text(
        slide, M - 0.02, 0.70, CW, 0.62,
        [{"text": title, "size": 26, "bold": True, "color": INK}],
    )
    box(slide, M, 1.43, 0.95, 0.055, ACCENT)
    box(slide, M, 1.452, CW, 0.008, LINE)
    footer(slide, len(prs.slides))
    return slide


# ----------------------------------------------------------------------------
# Slide 1 - Cover
# ----------------------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, W, H, BG_DARK)
box(s, 0.78, 0.70, 0.46, 0.46, ACCENT, rounded=True, radius=0.22)
add_text(
    s, 0.78, 0.70, 0.46, 0.46,
    [{"text": "M", "size": 18, "bold": True, "color": WHITE, "align": "c"}],
    anchor="m",
)
add_text(
    s, 1.38, 0.72, 6.0, 0.24,
    [{"text": "MAJORAGENT STUDIO", "size": 12, "bold": True, "color": WHITE}],
)
add_text(
    s, 1.38, 0.97, 6.0, 0.22,
    [{"text": "PROJECT OVERVIEW", "size": 9.5, "color": TEXT_DIM}],
)

add_text(
    s, 0.80, 2.00, 7.4, 0.30,
    [{"text": "创新实践III", "size": 13.5, "bold": True, "color": ACCENT}],
)
add_text(
    s, 0.74, 2.32, 7.9, 1.0,
    [{"text": "MajorAgent", "size": 58, "bold": True, "color": WHITE}],
)
add_text(
    s, 0.80, 3.38, 7.6, 0.55,
    [{"text": "面向非专业用户的实时可编辑演示文稿生成系统", "size": 24, "color": TEXT_LIGHT}],
)
box(s, 0.80, 4.18, 1.25, 0.065, ACCENT)
add_text(
    s, 0.80, 4.44, 7.4, 0.66,
    [{"text": "把“一次性生成”做成“生成—编辑—导出”的闭环", "size": 17, "color": TEXT_DIM}],
)
add_text(
    s, 0.80, 6.42, 8.0, 0.30,
    [{"text": "汇报人：王厚哲　｜　指导教师：XXX　｜　2026 年 12 月", "size": 12, "color": "8FA6C2"}],
)

box(s, 8.62, 1.55, 4.02, 4.55, PANEL_DARK, line=PANEL_LINE, rounded=True, radius=0.06)
add_text(
    s, 8.98, 1.80, 3.3, 0.28,
    [{"text": "从生成到可交付", "size": 12, "bold": True, "color": ACCENT}],
)
cover_rows = [
    ("01", "先出框架", "标题、章节、页面清单"),
    ("02", "逐页生成", "内容逐页生成，进度可见"),
    ("03", "随时修改", "直接操作 · 一句话改页"),
]
for i, (num, head, sub) in enumerate(cover_rows):
    ry = 2.28 + i * 1.10
    box(s, 8.98, ry, 0.52, 0.52, NAVY_2, rounded=True, radius=0.24)
    add_text(
        s, 8.98, ry, 0.52, 0.52,
        [{"text": num, "size": 11.5, "bold": True, "color": WHITE, "align": "c"}],
        anchor="m",
    )
    add_text(
        s, 9.72, ry - 0.05, 2.7, 0.32,
        [{"text": head, "size": 15.5, "bold": True, "color": WHITE}],
    )
    add_text(
        s, 9.72, ry + 0.31, 2.7, 0.30,
        [{"text": sub, "size": 10.5, "color": TEXT_DIM}],
    )
add_text(
    s, 8.98, 5.60, 3.35, 0.24,
    [{"text": "生成　·　编辑　·　导出", "size": 10, "color": "6F87A3"}],
)
add_notes(
    s,
    "开场：这是创新实践III的汇报。MajorAgent 是一个面向非专业用户的演示文稿生成与编辑系统。"
    "本次只介绍当前版本已经跑通的功能：新建、框架生成、逐页生成、编辑、主题与 HTML 导出。"
    "指导教师姓名仍为占位，请按实际填写。",
)

# ----------------------------------------------------------------------------
# Slide 2 - Contents
# ----------------------------------------------------------------------------
s = content_slide("CONTENTS", "汇报大纲")
items = [
    ("01", "背景与问题", "生成 ≠ 可交付，仍需人工修改"),
    ("02", "设计思路", "以 JSON Deck 为数据主线"),
    ("03", "已实现功能", "分级生成 · 三通道编辑 · 主题样板"),
    ("04", "系统实现", "当前架构 · 原型 · 版式渲染 · 接口"),
    ("05", "运行方式", "本地启动与演示路径"),
    ("06", "总结", "已完成内容与当前形态"),
]
for i, (num, head, desc) in enumerate(items):
    col, row = i % 2, i // 2
    x = 0.62 + col * 6.20
    y = 1.92 + row * 1.50
    box(s, x, y, 5.89, 1.26, LIGHT, line="E5EDF5", rounded=True, radius=0.07)
    add_text(
        s, x + 0.22, y + 0.20, 1.05, 0.80,
        [{"text": num, "size": 30, "bold": True, "color": ACCENT}],
    )
    add_text(
        s, x + 1.18, y + 0.26, 4.4, 0.36,
        [{"text": head, "size": 17, "bold": True, "color": INK}],
    )
    add_text(
        s, x + 1.18, y + 0.68, 4.5, 0.30,
        [{"text": desc, "size": 10.5, "color": MUTED}],
    )
add_notes(
    s,
    "汇报分六部分：背景与问题、设计思路、已实现功能、系统实现、运行方式和总结。"
    "全篇只介绍当前代码已经实现的功能。",
)

# ----------------------------------------------------------------------------
# Slide 3 - Overview
# ----------------------------------------------------------------------------
s = content_slide("01 / 背景与问题", "“生成—编辑—导出”架构")

flow = [
    (0.62, 2.05, "输入需求", "主题 / 要求"),
    (3.15, 2.15, "模型生成", "内容 + 版式"),
    (5.78, 2.17, "演示初稿", "看起来已经完整"),
]
for x, w, head, sub in flow:
    box(s, x, 1.92, w, 1.02, LIGHT, line="E1EAF3", rounded=True, radius=0.10)
    add_text(
        s, x + 0.16, 2.05, w - 0.3, 0.30,
        [{"text": head, "size": 14, "bold": True, "color": INK}],
    )
    add_text(
        s, x + 0.16, 2.43, w - 0.3, 0.28,
        [{"text": sub, "size": 10, "color": MUTED}],
    )
for ax in (2.74, 5.38):
    arrow_box(s, ax, 2.30, 0.32, 0.28)
gap_x, gap_w = 8.02, 2.31
box(s, gap_x, 1.92, gap_w, 1.02, ORANGE_BG, line="F3D3B0", rounded=True, radius=0.10)
add_text(
    s, gap_x + 0.14, 2.06, gap_w - 0.28, 0.32,
    [{"text": "人工修改", "size": 14, "bold": True, "color": "A5560E"}],
)
add_text(
    s, gap_x + 0.14, 2.42, gap_w - 0.28, 0.36,
    [{"text": "事实 · 措辞 · 版式 · 顺序", "size": 9.5, "color": "A5560E"}],
)
arrow_box(s, 10.40, 2.30, 0.30, 0.28)
box(s, 10.80, 1.92, 1.91, 1.02, NAVY, rounded=True, radius=0.10)
add_text(
    s, 10.80, 2.14, 1.91, 0.34,
    [{"text": "可交付", "size": 15, "bold": True, "color": WHITE, "align": "c"}],
)
add_text(
    s, 10.80, 2.48, 1.91, 0.24,
    [{"text": "能改 · 能导出", "size": 9.5, "color": "B9CCE0", "align": "c"}],
)

problems = [
    ("01", "重生成，轻修改", "改提示词后整份重来，已有的局部修改被覆盖。"),
    ("02", "改源码，门槛高", "HTML / Markdown / LaTeX 需要懂代码，非专业用户难以上手。"),
    ("03", "表示割裂", "生成代码、渲染 DOM、编辑对象之间缺少对应关系。"),
]
for i, (num, head, body) in enumerate(problems):
    x = 0.62 + i * 4.11
    box(s, x, 3.28, 3.86, 2.06, WHITE, line="E1EAF3", rounded=True, radius=0.06)
    add_text(s, x + 0.26, 3.44, 0.7, 0.42, [{"text": num, "size": 19, "bold": True, "color": ACCENT}])
    add_text(s, x + 0.26, 3.88, 3.3, 0.34, [{"text": head, "size": 15, "bold": True, "color": INK}])
    add_text(
        s, x + 0.26, 4.30, 3.34, 0.85,
        [{"text": body, "size": 10.5, "color": MUTED, "line": 1.3}],
    )

box(s, 0.62, 5.62, 12.09, 1.06, NAVY, rounded=True, radius=0.08)
add_text(
    s, 0.92, 5.62, 1.1, 1.06,
    [{"text": "范围", "size": 14, "bold": True, "color": ACCENT}],
    anchor="m",
)
add_text(
    s, 1.92, 5.62, 10.5, 1.06,
    [{"text": "本次汇报只介绍当前版本已跑通的功能：新建 → 生成框架 → 逐页生成 → 编辑 → 导出 HTML。",
      "size": 14, "color": WHITE}],
    anchor="m",
)
add_notes(
    s,
    "这张图是生成—编辑—导出这条链路。上面的流程说明发布一份演示文稿要经过哪些环节，"
    "下面三个问题是现有工具常见的难处：改一处要整份重生成；改源码门槛高；生成、渲染、编辑三套表示缺少对应。"
    "本次汇报只讲当前版本已经实现的部分：新建、生成框架、逐页生成、编辑和 HTML 导出。",
)

# ----------------------------------------------------------------------------
# Slide 4 - Data model
# ----------------------------------------------------------------------------
s = content_slide("02 / 设计思路", "一条主线：Slide IR")

box(s, 0.62, 1.92, 3.18, 1.30, LIGHT, line="E1EAF3", rounded=True, radius=0.08)
add_text(s, 0.86, 2.03, 2.7, 0.26, [{"text": "输入", "size": 10.5, "bold": True, "color": ACCENT}])
add_text(
    s, 0.86, 2.36, 2.72, 0.68,
    [{"text": "主题需求 · 章节数 · 初始样板", "size": 11.5, "color": INK, "line": 1.25}],
)
arrow_box(s, 3.90, 2.44, 0.32, 0.28)

box(s, 4.32, 1.92, 4.46, 1.30, NAVY, rounded=True, radius=0.08)
add_text(
    s, 4.58, 2.10, 3.95, 0.38,
    [{"text": "Slide IR · 当前实现", "size": 17, "bold": True, "color": WHITE}],
)
add_text(
    s, 4.58, 2.56, 3.95, 0.30,
    [{"text": "JSON Deck：Deck / Section / Slide / Theme", "size": 10.5, "color": "B9CCE0"}],
)
arrow_box(s, 8.94, 2.44, 0.32, 0.28)

box(s, 9.36, 1.92, 3.35, 1.30, LIGHT, line="E1EAF3", rounded=True, radius=0.08)
add_text(s, 9.60, 2.03, 2.9, 0.26, [{"text": "输出", "size": 10.5, "bold": True, "color": ACCENT}])
add_text(
    s, 9.60, 2.36, 2.9, 0.68,
    [{"text": "画布预览\nReveal.js HTML 导出", "size": 11.5, "color": INK, "line": 1.25}],
)

principles = [
    ("语义化", "页面、标题、版式、内容与备注都有明确字段。"),
    ("可渲染", "同一份 JSON 驱动画布，也渲染为 Reveal.js HTML。"),
    ("可编辑", "页面修改经接口写回 JSON，刷新后可重新加载。"),
    ("可导出", "导出接口读取当前 deck，生成 HTML 文件。"),
]
for i, (head, body) in enumerate(principles):
    x = 0.62 + i * 3.07
    box(s, x, 3.52, 2.86, 1.78, WHITE, line="E1EAF3", rounded=True, radius=0.06)
    box(s, x + 0.26, 3.72, 0.30, 0.045, ACCENT)
    add_text(s, x + 0.26, 3.86, 2.4, 0.32, [{"text": head, "size": 14.5, "bold": True, "color": INK}])
    add_text(
        s, x + 0.26, 4.27, 2.38, 0.80,
        [{"text": body, "size": 10.5, "color": MUTED, "line": 1.3}],
    )

box(s, 0.62, 5.58, 12.09, 1.05, ORANGE_BG, rounded=True, radius=0.08)
box(s, 0.62, 5.58, 0.09, 1.05, ACCENT)
add_text(
    s, 0.92, 5.78, 11.6, 0.70,
    [{"runs": [
        {"text": "当前实现：", "size": 12, "bold": True, "color": "A5560E"},
        {"text": "每份演示文稿保存为一个 decks/<id>.json；画布、编辑与导出都读写这一份数据。",
         "size": 12, "color": "7A4310"},
    ], "line": 1.3}],
)
add_notes(
    s,
    "当前的数据模型是 decks/<id>.json，也就是一个 JSON Deck。它包含标题、章节、页面、主题令牌等字段；"
    "每页包含 id、标题、版式、内容、备注与状态。这个数据模型是当前 Slide IR 的最小形式。"
    "画布读取它，保存接口修改它，导出接口也读取它。",
)

# ----------------------------------------------------------------------------
# Slide 5 - User flow
# ----------------------------------------------------------------------------
s = content_slide("02 / 设计思路", "用户流程")
steps = [
    ("STEP 01", "新建", "输入主题与要求，选择 4 / 5 / 6 节与初始样板；点击“生成大框架”。", "先定结构"),
    ("STEP 02", "生成框架", "得到标题、章节与页面标题；正文留空，页面状态为待生成。", "标题先行"),
    ("STEP 03", "逐页生成", "点“生成全部”“本节”或“生成此页”；每页完成后回填到画布。", "逐页填充"),
    ("STEP 04", "编辑", "画布双击改字，右侧改标题、版式与备注；或对话面板一句话改当前页。", "随时修改"),
    ("STEP 05", "导出", "点“导出 HTML”，下载 Reveal.js 演示文件，直接在浏览器播放。", "HTML 导出"),
]
card_w, gap = 2.32, 0.16
start_x = 0.55
box(s, start_x + 0.55, 2.31, 5 * card_w + 4 * gap - 1.10, 0.02, "CAD9E8")
for i, (tag, head, body, foot) in enumerate(steps):
    x = start_x + i * (card_w + gap)
    box(s, x, 2.62, card_w, 3.22, LIGHT, line="E1EAF3", rounded=True, radius=0.06)
    cx = x + card_w / 2 - 0.21
    box(s, cx, 2.10, 0.42, 0.42, NAVY, rounded=True, radius=0.50)
    add_text(
        s, cx, 2.10, 0.42, 0.42,
        [{"text": str(i + 1), "size": 13, "bold": True, "color": WHITE, "align": "c"}],
        anchor="m",
    )
    add_text(
        s, x + 0.18, 2.78, card_w - 0.36, 0.20,
        [{"text": tag, "size": 8, "bold": True, "color": ACCENT}],
    )
    add_text(
        s, x + 0.18, 3.02, card_w - 0.36, 0.38,
        [{"text": head, "size": 17, "bold": True, "color": INK}],
    )
    box(s, x + 0.18, 3.50, 0.5, 0.03, "D6E2EE")
    add_text(
        s, x + 0.18, 3.62, card_w - 0.36, 1.55,
        [{"text": body, "size": 10.5, "color": MUTED, "line": 1.38}],
    )
    box(s, x + 0.18, 5.27, card_w - 0.36, 0.012, "D6E2EE")
    add_text(
        s, x + 0.18, 5.38, card_w - 0.36, 0.28,
        [{"text": "→  " + foot, "size": 10, "bold": True, "color": BLUE}],
    )

box(s, 0.62, 6.14, 12.09, 0.62, LIGHT_BLUE, rounded=True, radius=0.10)
add_text(
    s, 0.90, 6.14, 11.5, 0.62,
    [{"runs": [
        {"text": "生成粒度：", "size": 11.5, "bold": True, "color": BLUE},
        {"text": "全部 / 本节 / 单页；全部与本节只补齐未完成页，结果通过 SSE 实时回传。",
         "size": 11.5, "color": INK},
    ]}],
    anchor="m",
)
add_notes(
    s,
    "用户流程分五步：新建时输入主题、选择章节数和初始样板，点击生成大框架；"
    "系统先返回标题、章节和页面标题，正文留空；然后按全部、本节或单页触发生成；"
    "完成后可以在画布或右侧面板直接编辑，也可以用对话面板改当前页；最后导出 HTML。",
)

# ----------------------------------------------------------------------------
# Slide 6 - Hierarchical generation
# ----------------------------------------------------------------------------
s = content_slide("03 / 已实现功能 · 生成", "分级生成")
stages = [
    ("阶段一", "框架生成", "标题 / 章节 / 页面", "模型返回标题、章节与页面标题；正文留空，版式采用默认或模型给出的结果。"),
    ("阶段二", "页级生成", "每次 1 页", "一次生成一页：标题、版式、content 与演讲备注。"),
    ("阶段三", "流式保存", "SSE 事件流", "服务端逐页推送结果，前端根据事件更新进度并展示新页面。"),
]
for i, (tag, head, budget, body) in enumerate(stages):
    x = 0.62 + i * 4.15
    box(s, x, 1.92, 3.80, 2.10, WHITE, line="E1EAF3", rounded=True, radius=0.06)
    add_text(s, x + 0.24, 2.06, 3.3, 0.22, [{"text": tag, "size": 9, "bold": True, "color": ACCENT}])
    add_text(s, x + 0.24, 2.34, 3.3, 0.38, [{"text": head, "size": 17, "bold": True, "color": INK}])
    box(s, x + 0.24, 2.80, 2.25, 0.36, ORANGE_BG, rounded=True, radius=0.30)
    add_text(
        s, x + 0.24, 2.80, 2.25, 0.36,
        [{"text": budget, "size": 10, "bold": True, "color": "A5560E", "align": "c"}],
        anchor="m",
    )
    add_text(
        s, x + 0.24, 3.29, 3.30, 0.62,
        [{"text": body, "size": 10.5, "color": MUTED, "line": 1.3}],
    )
for ax in (4.47, 8.62):
    arrow_box(s, ax, 2.83, 0.30, 0.28)

box(s, 0.62, 4.34, 6.35, 2.20, LIGHT, line="E1EAF3", rounded=True, radius=0.06)
add_text(s, 0.88, 4.48, 5.8, 0.32, [{"text": "生成入口", "size": 14, "bold": True, "color": INK}])
sched = [
    ("生成全部", "只补未完成页"),
    ("本节", "生成该章节未完成页"),
    ("生成此页", "对选中页单独生成"),
    ("离线兜底", "无 Key 或 DECK_MOCK=1"),
]
for i, (head, body) in enumerate(sched):
    col, row = i % 2, i // 2
    x = 0.88 + col * 3.02
    y = 4.96 + row * 0.70
    add_text(s, x, y, 0.12, 0.24, [{"text": "•", "size": 13, "bold": True, "color": ACCENT}])
    add_text(
        s, x + 0.18, y - 0.01, 2.75, 0.56,
        [{"runs": [
            {"text": head + "  ", "size": 10.5, "bold": True, "color": INK},
            {"text": body, "size": 9.5, "color": MUTED},
        ], "line": 1.2}],
    )

box(s, 7.18, 4.34, 5.53, 2.20, NAVY, rounded=True, radius=0.06)
add_text(s, 7.46, 4.48, 4.9, 0.32, [{"text": "当前实现", "size": 12, "bold": True, "color": ACCENT}])
stats = [("3 种", "生成粒度"), ("9 种", "内置版式"), ("1 份", "每份一个 JSON")]
for i, (num, label) in enumerate(stats):
    x = 7.46 + i * 1.74
    add_text(s, x, 5.02, 1.66, 0.52, [{"text": num, "size": 25, "bold": True, "color": WHITE}])
    add_text(s, x, 5.62, 1.58, 0.48, [{"text": label, "size": 9.5, "color": "B9CCE0", "line": 1.15}])
add_notes(
    s,
    "生成分三个阶段。第一，框架生成：一次模型调用返回标题、章节和页面标题，正文留空；"
    "第二，页级生成：每次生成一页，拿到标题、版式、内容和备注；"
    "第三，服务端把每页结果写入 JSON，并通过 SSE 逐页推送给前端。"
    "生成是顺序逐页执行的，SSE 传输的是页级事件，不是逐字输出。触发入口有生成全部、本节和生成此页；没有 API Key 时使用离线内容。",
)

# ----------------------------------------------------------------------------
# Slide 7 - Three editing channels
# ----------------------------------------------------------------------------
s = content_slide("03 / 已实现功能 · 编辑", "三通道编辑")
channels = [
    ("通道一 · 默认", "直接操作", [
        "画布双击文本，失焦保存",
        "右侧改标题、版式、备注，增删要点",
        "页面可上移、下移、删除",
        "撤销：前端最多 30 步",
    ]),
    ("通道二 · 默认", "对话改页", [
        "选中一页，在对话面板输入指令",
        "模型返回修改后的整页 JSON 并保存",
        "离线规则支持改标题、加/删要点、切换部分版式",
        "全局主题指令：深色 / 浅色",
    ]),
    ("通道三 · 全局", "主题样板", [
        "6 套内置主题一键切换",
        "输入风格描述生成自定义主题",
        "内置主题可预览 3 页样板",
        "套用后画布与导出共用 tokens",
    ]),
]
for i, (tag, head, bullets) in enumerate(channels):
    x = 0.62 + i * 4.11
    box(s, x, 1.92, 3.86, 2.62, WHITE, line="E1EAF3", rounded=True, radius=0.06)
    add_text(s, x + 0.24, 2.06, 3.2, 0.22, [{"text": tag, "size": 9, "bold": True, "color": ACCENT}])
    add_text(s, x + 0.24, 2.34, 3.2, 0.38, [{"text": head, "size": 17, "bold": True, "color": INK}])
    paras = []
    for b in bullets:
        paras.append({"text": "•  " + b, "size": 10, "color": MUTED, "line": 1.35, "after": 5})
    add_text(s, x + 0.24, 2.84, 3.38, 1.60, paras)

add_text(s, 0.62, 4.76, 6.0, 0.28, [{"text": "一次修改的保存流程", "size": 13, "bold": True, "color": INK}])
flow = ["用户操作", "前端更新", "保存接口", "字段归一化", "写入 JSON", "刷新 / 导出"]
fw, fgap = 1.68, 0.28
for i, label in enumerate(flow):
    x = 0.62 + i * (fw + fgap)
    fill = NAVY if i == len(flow) - 1 else LIGHT_BLUE
    color = WHITE if i == len(flow) - 1 else INK
    box(s, x, 5.18, fw, 0.74, fill, rounded=True, radius=0.22)
    add_text(
        s, x, 5.18, fw, 0.74,
        [{"text": label, "size": 10, "bold": True, "color": color, "align": "c"}],
        anchor="m",
    )
    if i < len(flow) - 1:
        add_text(
            s, x + fw, 5.18, fgap, 0.74,
            [{"text": "→", "size": 13, "bold": True, "color": ACCENT, "align": "c"}],
            anchor="m",
        )
box(s, 0.62, 6.18, 12.09, 0.56, ORANGE_BG, rounded=True, radius=0.12)
add_text(
    s, 0.88, 6.18, 11.6, 0.56,
    [{"text": "当前保存方式：编辑直接写入 JSON；撤销使用前端 deck 快照（最多 30 步），刷新后清空。",
      "size": 11, "color": "7A4310"}],
    anchor="m",
)
add_notes(
    s,
    "当前界面有三类编辑入口。第一类是直接操作：在画布双击文本、失焦保存，右侧面板可以改标题、版式、备注以及增删要点，"
    "页面可以上移、下移、删除；前端保留最多 30 步撤销，刷新后撤销历史清空。"
    "第二类是对话改页：选中一页输入指令，模型返回修改后的整页 JSON；离线时用规则兜底。"
    "第三类是主题样板：切换内置主题或输入风格描述生成主题。这里没有高级代码编辑通道。"
    "编辑会直接保存到 JSON，没有先预览再提交的步骤。",
)

# ----------------------------------------------------------------------------
# Slide 8 - Themes and templates
# ----------------------------------------------------------------------------
s = content_slide("03 / 已实现功能 · 主题", "主题与样板")
steps6 = [
    ("S1", "内置主题", "6 套：简约白、深色科技、清爽蓝、学术米、衬线学术、森林绿"),
    ("S2", "风格描述", "输入一句话，如“深色科技风，蓝色强调”"),
    ("S3", "生成配色", "模型返回名称、5 个色值与字体；色值按 #RRGGBB 校验"),
    ("S4", "关键词兜底", "模型不可用时按关键词匹配内置主题"),
    ("S5", "样板预览", "内置主题可查看 3 页样板"),
    ("S6", "应用到整份", "写入 deck.tokens；画布与导出共用"),
]
for i, (tag, head, body) in enumerate(steps6):
    col, row = i % 3, i // 3
    x = 0.62 + col * 2.44
    y = 1.92 + row * 1.62
    box(s, x, y, 2.26, 1.46, LIGHT, line="E1EAF3", rounded=True, radius=0.07)
    add_text(s, x + 0.18, y + 0.13, 1.5, 0.22, [{"text": tag, "size": 9.5, "bold": True, "color": ACCENT}])
    add_text(s, x + 0.18, y + 0.38, 1.95, 0.30, [{"text": head, "size": 12.5, "bold": True, "color": INK}])
    add_text(
        s, x + 0.18, y + 0.75, 1.92, 0.64,
        [{"text": body, "size": 9, "color": MUTED, "line": 1.22}],
    )

box(s, 8.20, 1.92, 4.51, 3.08, NAVY, rounded=True, radius=0.06)
add_text(s, 8.46, 2.06, 3.9, 0.24, [{"text": "输入", "size": 10, "bold": True, "color": ACCENT}])
add_text(
    s, 8.46, 2.34, 3.96, 0.80,
    [{"text": "6 套内置主题任选一套\n或输入风格描述，例如“深色科技风，蓝色强调”",
      "size": 10.5, "color": TEXT_LIGHT, "line": 1.3}],
)
box(s, 8.46, 3.15, 3.98, 0.012, PANEL_LINE)
add_text(s, 8.46, 3.28, 3.9, 0.24, [{"text": "输出", "size": 10, "bold": True, "color": ACCENT}])
add_text(
    s, 8.46, 3.56, 3.98, 1.22,
    [{"text": "主题名、背景 / 正文 / 主色 / 强调 / 弱化色、字体\n写入 deck 的 theme、theme_name、tokens\n内置主题支持 3 页样板预览",
      "size": 10.5, "color": TEXT_LIGHT, "line": 1.32}],
)
add_text(
    s, 8.46, 4.62, 3.95, 0.26,
    [{"text": "模型不可用时自动按关键词回退", "size": 8.8, "color": "7E96B2"}],
)

box(s, 0.62, 5.12, 12.09, 1.42, ORANGE_BG, rounded=True, radius=0.06)
box(s, 0.62, 5.12, 0.09, 1.42, ACCENT)
add_text(s, 0.92, 5.28, 5.8, 0.28, [{"text": "当前主题能力", "size": 11.5, "bold": True, "color": "A5560E"}])
add_text(
    s, 0.92, 5.60, 11.4, 0.36,
    [{"text": "6 套内置主题；输入风格描述可生成自定义主题；内置主题支持 3 页样板预览。",
      "size": 10.5, "color": "7A4310"}],
)
add_text(s, 0.92, 6.02, 5.8, 0.28, [{"text": "作用范围", "size": 11.5, "bold": True, "color": "A5560E"}])
add_text(
    s, 0.92, 6.31, 11.4, 0.28,
    [{"text": "主题只改变配色、字体与页面样式，不修改页面内容；画布与 HTML 导出共用同一组 tokens。",
      "size": 10.5, "color": "7A4310"}],
)
add_notes(
    s,
    "当前主题能力有三类：6 套内置主题；输入风格描述生成自定义主题；内置主题可以打开 3 页样板预览。"
    "模型返回主题名、背景、正文、主色、强调色、弱化色和字体，色值会按 #RRGGBB 校验；模型不可用时按关键词匹配内置主题。"
    "主题最终写入 deck 的 theme、theme_name、tokens，只改变配色、字体和页面样式，不修改页面内容。",
)

# ----------------------------------------------------------------------------
# Slide 9 - Current architecture
# ----------------------------------------------------------------------------
s = content_slide("04 / 系统实现 · 架构", "当前架构")
layers = [
    ("交互层", "编辑器 / 大纲树 / 画布 / 内容·样板·对话面板", "原生 HTML / CSS / JS、contenteditable、Fetch"),
    ("服务层", "HTTP API / SSE 生成 / 文件存储", "Python 标准库 http.server、Threading、RLock"),
    ("能力层", "框架生成 / 页级生成 / 自然语言改页 / 主题生成", "DeepSeek Chat Completions（JSON）、urllib"),
    ("渲染层", "画布预览 / Reveal.js HTML 导出", "前端渲染、deck_render.py、Reveal.js 5.1 CDN"),
    ("数据层", "Deck JSON / 主题令牌 / 示例样本", "decks/*.json、内置 6 套主题"),
]
for i, (label, modules, tech) in enumerate(layers):
    y = 1.90 + i * 0.90
    box(s, 0.62, y, 1.86, 0.78, NAVY, rounded=True, radius=0.10)
    add_text(
        s, 0.62, y, 1.86, 0.78,
        [{"text": label, "size": 14, "bold": True, "color": WHITE, "align": "c"}],
        anchor="m",
    )
    box(s, 2.56, y, 10.15, 0.78, LIGHT, line="E1EAF3", rounded=True, radius=0.10)
    add_text(
        s, 2.82, y, 5.55, 0.78,
        [{"text": modules, "size": 12.5, "bold": True, "color": INK}],
        anchor="m",
    )
    box(s, 8.48, y + 0.20, 0.012, 0.38, "D5E0EB")
    add_text(
        s, 8.68, y, 3.85, 0.78,
        [{"text": tech, "size": 10, "color": MUTED}],
        anchor="m",
    )
add_text(
    s, 0.62, 6.56, 12.05, 0.30,
    [{"text": "以上为当前代码实际使用的模块与依赖；服务端仅用 Python 标准库，无数据库与前端构建工具。",
      "size": 10, "color": MUTED}],
)
add_notes(
    s,
    "当前架构分五层：交互层是原生 HTML/CSS/JS，用 contenteditable 和 Fetch；"
    "服务层是 Python 标准库的 HTTP 服务，提供 REST 和 SSE，使用 Threading 与 RLock；"
    "能力层调用 DeepSeek 的 OpenAI 兼容聊天接口并解析 JSON；"
    "渲染层由前端画布和 deck_render.py 的 Reveal.js HTML 导出组成；"
    "数据层就是 decks 目录下的 JSON 文件和内置 6 套主题。",
)

# ----------------------------------------------------------------------------
# Slide 10 - Current prototype
# ----------------------------------------------------------------------------
s = content_slide("04 / 系统实现 · 原型", "当前原型")
shot = Path(__file__).resolve().parent.parent / "decks" / "ui_shot.png"
box(s, 0.56, 1.83, 6.47, 4.45, WHITE, line="E1EAF3", rounded=True, radius=0.03)
s.shapes.add_picture(str(shot), Inches(0.62), Inches(1.88), width=Inches(6.35), height=Inches(4.366))
add_text(
    s, 0.62, 6.34, 6.35, 0.26,
    [{"text": "MajorAgent Studio：左侧大框架 · 中间画布 · 右侧内容 / 样板 / 对话",
      "size": 9.5, "color": MUTED}],
)

box(s, 7.24, 1.88, 5.47, 2.46, GREEN_BG, line="D8EBDF", rounded=True, radius=0.05)
add_text(s, 7.50, 2.02, 4.9, 0.30, [{"text": "已经可用", "size": 12.5, "bold": True, "color": GREEN}])
done = [
    "大框架生成；按节 / 按页 / 全部逐页生成，SSE 推送",
    "双击改字、换版式、页排序增删，撤销与自动保存",
    "选中页自然语言修改（模型 + 规则兜底）",
    "6 套内置主题 + 风格描述生成主题，导出 HTML",
]
paras = [{"text": "✓  " + t, "size": 10.5, "color": INK, "line": 1.25, "after": 4} for t in done]
add_text(s, 7.50, 2.42, 4.95, 1.80, paras)

box(s, 7.24, 4.50, 5.47, 1.80, ORANGE_BG, line="F3D9BD", rounded=True, radius=0.05)
add_text(s, 7.50, 4.64, 4.9, 0.30, [{"text": "实现特点", "size": 12.5, "bold": True, "color": "A5560E"}])
todo = [
    "Python 标准库 HTTP 服务，零第三方 Web 依赖",
    "decks/*.json 即数据源，可直接查看与备份",
    "无 API Key 或 DECK_MOCK=1 时使用离线内容",
    "SSE 逐页推送进度与结果，页面状态可见",
]
paras = [{"text": "→  " + t, "size": 10.5, "color": "7A4310", "line": 1.25, "after": 4} for t in todo]
add_text(s, 7.50, 5.02, 4.95, 1.15, paras)

add_text(
    s, 7.24, 6.36, 5.47, 0.50,
    [{"text": "启动：python src/webapp.py", "size": 9.2, "color": MUTED, "line": 1.2, "after": 2},
     {"text": "访问：http://127.0.0.1:7861", "size": 9.2, "color": MUTED, "line": 1.2}],
)
add_notes(
    s,
    "这是当前可以运行的原型界面：左侧是大框架，中间是画布，右侧有内容、样板和对话三个面板。"
    "已经可用的功能包括框架生成、按节/按页/全部生成、SSE 推送、画布与右侧面板编辑、自然语言改页、主题切换和 HTML 导出。"
    "Studio 服务端只使用 Python 标准库，数据保存在 decks 目录的 JSON 文件中；没有 API Key 时使用离线内容。",
)

# ----------------------------------------------------------------------------
# Slide 11 - Layouts and rendering
# ----------------------------------------------------------------------------
s = content_slide("04 / 系统实现 · 版式与渲染", "版式与渲染")
layouts = [
    ("bullets", "要点列表", "标题 + 要点列表"),
    ("two_col", "左右对比", "左右两栏对照"),
    ("timeline", "时间线", "年份 / 阶段节点"),
    ("stats", "数据指标", "关键数字 + 说明"),
    ("cards", "卡片", "多张卡片并排"),
    ("flow", "流程", "步骤 + 箭头"),
    ("quote", "引语", "引文 + 出处"),
    ("table", "表格", "表头 + 数据行"),
    ("image_text", "图文（占位）", "左侧要点 + 右侧配图占位"),
]
for i, (lid, name, desc) in enumerate(layouts):
    col, row = i % 3, i // 3
    x = 0.62 + col * 2.56
    y = 1.92 + row * 1.48
    box(s, x, y, 2.38, 1.30, LIGHT, line="E1EAF3", rounded=True, radius=0.06)
    add_text(
        s, x + 0.17, y + 0.10, 2.0, 0.20,
        [{"text": lid, "size": 8.5, "color": ACCENT, "font": "Consolas", "bold": True}],
    )
    add_text(
        s, x + 0.17, y + 0.33, 2.05, 0.30,
        [{"text": name, "size": 12.5, "bold": True, "color": INK}],
    )
    add_text(
        s, x + 0.17, y + 0.71, 2.0, 0.45,
        [{"text": desc, "size": 9, "color": MUTED, "line": 1.2}],
    )

box(s, 8.38, 1.92, 4.33, 4.26, NAVY, rounded=True, radius=0.06)
add_text(s, 8.64, 2.10, 3.8, 0.28, [{"text": "渲染与导出", "size": 12, "bold": True, "color": ACCENT}])
render_bullets = [
    "画布：前端按 deck.tokens 渲染封面与各页",
    "导出：deck_render.py 读取同一份 deck",
    "入口：顶部“导出 HTML”或 GET /api/decks/{id}/export",
    "产物：Reveal.js HTML（5.1，通过 CDN 引入）",
    "导出文件可直接在浏览器中播放",
]
paras = []
for b in render_bullets:
    paras.append({"text": "•  " + b, "size": 10.2, "color": TEXT_LIGHT, "line": 1.35, "after": 8})
add_text(s, 8.64, 2.52, 3.82, 3.14, paras)
add_text(s, 8.64, 5.58, 3.8, 0.26, [{"text": "当前导出格式：HTML", "size": 9.5, "color": "8FA6C2"}])
add_text(
    s, 0.62, 6.32, 12.05, 0.28,
    [{"text": "注：图文版式当前为配图占位，不读取真实图片；文本部分仍可编辑。",
      "size": 9.5, "color": MUTED}],
)
add_notes(
    s,
    "当前前端支持 9 种版式：要点列表、左右对比、时间线、数据指标、卡片、流程、引语、表格和图文。"
    "图文版式目前只是配图占位，右侧显示 image_query，不读取真实图片。"
    "画布用 deck.tokens 渲染；导出时由 deck_render.py 读取同一份 deck，生成 Reveal.js HTML，Reveal.js 5.1 通过 CDN 引入。"
    "当前导出格式只有 HTML。",
)

# ----------------------------------------------------------------------------
# Slide 12 - API and data
# ----------------------------------------------------------------------------
s = content_slide("04 / 系统实现 · 接口与数据", "接口与数据")
cards = [
    ("01", "HTTP 接口", "读取 / 创建 / 保存 deck；按 deck、slide 路径操作章节、页面、版式与主题。"),
    ("02", "SSE 生成流", "POST /api/decks/{id}/generate 返回事件流；start / progress / slide / error / done。"),
    ("03", "数据存储", "每份 deck 一个 JSON（decks/<id>.json）；写临时文件后原子替换，读写加锁。"),
    ("04", "离线兜底", "无 API Key 或 DECK_MOCK=1 时不调用模型；解析失败时回退到内置内容 / 规则。"),
]
for i, (num, head, body) in enumerate(cards):
    col, row = i % 2, i // 2
    x = 0.62 + col * 6.20
    y = 1.92 + row * 2.04
    box(s, x, y, 5.89, 1.86, WHITE, line="E1EAF3", rounded=True, radius=0.06)
    add_text(s, x + 0.26, y + 0.18, 0.85, 0.42, [{"text": num, "size": 20, "bold": True, "color": ACCENT}])
    add_text(s, x + 1.12, y + 0.24, 4.5, 0.36, [{"text": head, "size": 16, "bold": True, "color": INK}])
    add_text(
        s, x + 0.26, y + 0.82, 5.32, 0.86,
        [{"text": body, "size": 11, "color": MUTED, "line": 1.35}],
    )

box(s, 0.62, 6.05, 12.09, 0.76, NAVY, rounded=True, radius=0.10)
add_text(
    s, 0.92, 6.05, 11.5, 0.76,
    [{"text": "模型接口：DeepSeek OpenAI 兼容；服务端用标准库 urllib 请求，返回 JSON 后归一化为页面字段。",
      "size": 12.5, "color": WHITE}],
    anchor="m",
)
add_notes(
    s,
    "接口分几类：读取、创建、保存 deck；按 deck 和 slide 路径操作章节、页面、版式与主题；生成使用 SSE 事件流，事件包括 start、progress、slide、error、done；"
    "导出使用 GET /api/decks/{id}/export。数据以每份 deck 一个 JSON 文件存储，保存时先写临时文件再原子替换，读写都加锁。"
    "没有 API Key 或设置 DECK_MOCK=1 时，框架、页面、编辑和主题都有离线内容或规则兜底；模型返回的 JSON 解析失败时也会回退。",
)

# ----------------------------------------------------------------------------
# Slide 13 - How to run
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
    add_text(s, x + 0.22, y + 0.16, 2.2, 0.22, [{"text": label, "size": 10, "bold": True, "color": ACCENT}])
    add_text(s, x + 0.22, y + 0.47, 2.35, 0.36, [{"text": highlight, "size": 16.5, "bold": True, "color": INK}])
    add_text(
        s, x + 0.22, y + 0.94, 2.35, 0.78,
        [{"text": body, "size": 9.8, "color": MUTED, "line": 1.3}],
    )

box(s, 0.62, 6.30, 12.09, 0.56, LIGHT_BLUE, rounded=True, radius=0.10)
add_text(
    s, 0.90, 6.30, 11.5, 0.56,
    [{"text": "首次启动且 decks/ 为空时复制示例 deck；之后默认加载最近修改的一份，也可点击“新建”创建。",
      "size": 11, "color": INK}],
    anchor="m",
)
add_notes(
    s,
    "运行方式：在项目根目录的 PowerShell 里执行 python src/webapp.py，或运行 run_webui.ps1，然后浏览器打开 http://127.0.0.1:7861。"
    "默认会读取 .env 里的 DEEPSEEK_API_KEY；没有配置时自动使用离线内容。"
    "离线演示可以设 DECK_MOCK=1。端口用 DECK_PORT 修改。"
    "如果 PowerShell 拦截脚本，可以用 powershell -NoProfile -ExecutionPolicy Bypass -File .\\run_webui.ps1。"
    "首次启动且 decks 目录为空时，会复制示例 deck；之后默认加载最近修改的一份。",
)

# ----------------------------------------------------------------------------
# Slide 14 - Summary / closing
# ----------------------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, W, H, BG_DARK)
box(s, 0.78, 0.56, 0.13, 0.13, ACCENT)
add_text(s, 1.00, 0.46, 8.0, 0.28, [{"text": "06 / 总结", "size": 10.5, "bold": True, "color": ACCENT}])
add_text(
    s, 0.76, 0.76, 11.8, 0.66,
    [{"text": "总结", "size": 30, "bold": True, "color": WHITE}],
)
box(s, 0.78, 1.50, 1.10, 0.06, ACCENT)

summary_cards = [
    ("已实现", [
        "可运行的 Web 原型",
        "生成 → 编辑 → 导出 HTML",
        "覆盖新建、生成、编辑与主题",
    ]),
    ("当前形态", [
        "Python 标准库 + 原生 JS",
        "DeepSeek API 生成；JSON 文件存储",
        "无 API Key 时离线兜底",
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
    add_text(s, x + 0.26, 2.10, 3.0, 0.40, [{"text": head, "size": 20, "bold": True, "color": ACCENT}])
    box(s, x + 0.26, 2.58, 0.60, 0.035, ACCENT)
    paras = [
        {"text": line, "size": 11.5, "color": TEXT_LIGHT, "line": 1.35, "after": 10}
        for line in lines
    ]
    add_text(s, x + 0.26, 2.76, 3.08, 1.95, paras)

add_text(
    s, 0.78, 5.24, 11.8, 0.62,
    [{"text": "谢谢！敬请批评指正", "size": 30, "bold": True, "color": WHITE, "align": "c"}],
)
add_text(
    s, 0.78, 5.90, 11.8, 0.30,
    [{"text": "MajorAgent · 面向非专业用户的实时可编辑演示文稿生成系统",
      "size": 12, "color": TEXT_DIM, "align": "c"}],
)
add_text(
    s, W - M - 1.2, 7.09, 1.2, 0.26,
    [{"text": f"{TOTAL_SLIDES:02d} / {TOTAL_SLIDES:02d}", "size": 8.5, "color": "5B6B80", "align": "r"}],
)
add_notes(
    s,
    "总结：当前已经实现了一个可运行的 Web 原型，覆盖新建、框架生成、逐页生成、直接编辑、自然语言改页、主题与 HTML 导出。"
    "技术形态是 Python 标准库加原生 JS，DeepSeek 负责生成，数据存 JSON 文件，没有 API Key 时使用离线内容。"
    "以上是本次汇报的全部内容，谢谢。",
)

# ----------------------------------------------------------------------------
# Save
# ----------------------------------------------------------------------------
out = Path(__file__).resolve().parent.parent / "MajorAgent_项目简介.pptx"
prs.core_properties.title = "MajorAgent 项目简介"
prs.core_properties.subject = "面向非专业用户的实时可编辑演示文稿生成系统"
prs.core_properties.author = "MajorAgent"
prs.save(str(out))
print(f"Saved {out} ({len(prs.slides)} slides)")
