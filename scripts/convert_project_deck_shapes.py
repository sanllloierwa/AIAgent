# -*- coding: utf-8 -*-
"""Convert the three flow diagrams in the project deck from pictures to native shapes/text boxes.

Input : MajorAgent_项目简介.pptx
Output: MajorAgent_项目简介_可编辑版.pptx

Only slides 3, 4 and 5 are touched.  The system screenshot on slide 11 is
kept as a picture because it is evidence of the actual running UI.
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "MajorAgent_项目简介.pptx"
OUT = ROOT / "MajorAgent_项目简介_可编辑版.pptx"
EMU = 914400

FONT = "Microsoft YaHei"
NAVY = "17324D"
ORANGE = "E67E22"
BLUE = "2E86AB"
INK = "1B2A3A"
MUTED = "6B7A8C"
LIGHT_ORANGE = "FFF4E8"
LIGHT_ORANGE_LINE = "F0D4B8"
LIGHT_GRAY = "EEF2F6"
LIGHT_GRAY_LINE = "DCE5EE"
SOFT_BLUE = "F8FAFD"
SOFT_BLUE_LINE = "CED8E4"
HUMAN_PANEL = "FFF8F2"
TOOL_PANEL = "F2F9FE"
HUMAN_LINE = "EBCBA8"
SOFT_WHITE = "FFFFFF"
WHITE = "FFFFFF"
ARROW = "A9BCD0"
DARK_TEXT = "394B5D"
ORANGE_TEXT = "A5560E"
CARD_ORANGE = "FFE7CC"
LEGEND_BLUE = "F8FAFD"

ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
ANCHOR = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value.lstrip("#"))


def style_run(run, size, bold=False, color=INK, italic=False):
    run.font.size = Pt(size)
    run.font.bold = bool(bold)
    run.font.italic = bool(italic)
    run.font.color.rgb = rgb(color)
    run.font.name = FONT
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        node = rpr.find(qn(tag))
        if node is None:
            node = rpr.makeelement(qn(tag), {})
            rpr.append(node)
        node.set("typeface", FONT)


def add_paragraphs(tf, paras, default_align="c", default_color=INK):
    for i, spec in enumerate(paras):
        if isinstance(spec, str):
            spec = {"text": spec}
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ALIGN.get(spec.get("align", default_align), PP_ALIGN.CENTER)
        p.line_spacing = spec.get("line", 1.05)
        p.space_before = Pt(spec.get("before", 0))
        p.space_after = Pt(spec.get("after", 0))
        runs = spec.get("runs") or [{"text": spec.get("text", "")}]
        for rs in runs:
            run = p.add_run()
            run.text = str(rs.get("text", ""))
            style_run(
                run,
                size=rs.get("size", spec.get("size", 10)),
                bold=rs.get("bold", spec.get("bold", False)),
                color=rs.get("color", spec.get("color", default_color)),
                italic=rs.get("italic", spec.get("italic", False)),
            )


def add_text(slide, x, y, w, h, paras, anchor="t", margins=(0, 0, 0, 0),
             default_align="l", default_color=INK):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = (
        Inches(v) for v in margins
    )
    tf.vertical_anchor = ANCHOR[anchor]
    add_paragraphs(tf, paras, default_align=default_align, default_color=default_color)
    return box


def add_shape(slide, kind, x, y, w, h, fill=None, line=None, line_w=1.0,
              radius=None, paras=None, anchor="m", margins=(0.02, 0.01, 0.02, 0.01),
              default_align="c", default_color=INK):
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.shadow.inherit = False
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(line_w)
    if radius is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        shape.adjustments[0] = radius
    if paras:
        tf = shape.text_frame
        tf.word_wrap = True
        tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = (
            Inches(v) for v in margins
        )
        tf.vertical_anchor = ANCHOR[anchor]
        add_paragraphs(tf, paras, default_align=default_align, default_color=default_color)
    return shape


def add_arrow(slide, x1, y1, x2, y2, color=ARROW, width=1.25, both=False):
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                      Inches(x2), Inches(y2))
    try:
        conn.shadow.inherit = False
    except Exception:
        pass
    conn.line.color.rgb = rgb(color)
    conn.line.width = Pt(width)
    ln = conn.line._get_or_add_ln()
    for tag in ("a:headEnd", "a:tailEnd"):
        for el in ln.findall(qn(tag)):
            ln.remove(el)
    if both:
        head = ln.makeelement(qn("a:headEnd"), {"type": "triangle", "w": "med", "len": "med"})
        ln.append(head)
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    return conn


class Mapper:
    def __init__(self, pic, image_w, image_h):
        self.x0 = pic.left / EMU
        self.y0 = pic.top / EMU
        self.w = pic.width / EMU
        self.h = pic.height / EMU
        self.sx = self.w / image_w
        self.sy = self.h / image_h

    def box(self, x, y, w, h):
        return (self.x0 + x * self.sx, self.y0 + y * self.sy,
                w * self.sx, h * self.sy)

    def box_xyxy(self, x0, y0, x1, y1):
        return self.box(x0, y0, x1 - x0, y1 - y0)

    def point(self, x, y):
        return (self.x0 + x * self.sx, self.y0 + y * self.sy)


def take_picture(slide, expected_width, expected_height):
    pics = [sh for sh in slide.shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE]
    if len(pics) != 1:
        raise RuntimeError(f"expected one picture, found {len(pics)}")
    pic = pics[0]
    mapper = Mapper(pic, expected_width, expected_height)
    pic._element.getparent().remove(pic._element)
    return mapper


def add_label(slide, m, x, y, w, h, text, size, color=MUTED, bold=False,
              align="l"):
    px, py, pw, ph = m.box(x, y, w, h)
    return add_text(slide, px, py, pw, ph,
                    [{"text": text, "size": size, "bold": bold, "color": color,
                      "align": align}],
                    default_align=align, default_color=color)


# ---------------------------------------------------------------------------
# Slide 3 - traditional manual flow
# ---------------------------------------------------------------------------
def rebuild_slide3(slide):
    m = take_picture(slide, 2800, 980)

    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box_xyxy(40, 30, 2760, 420),
              fill=HUMAN_PANEL, line=None, radius=0.08)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box_xyxy(40, 470, 2760, 830),
              fill=TOOL_PANEL, line=None, radius=0.08)

    add_shape(slide, MSO_SHAPE.OVAL, *m.box(78, 140, 150, 150), fill=ORANGE,
              line=None, paras=[{"text": "人", "size": 18.5, "bold": True, "color": WHITE}],
              margins=(0, 0, 0, 0))
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(70, 550, 160, 170),
              fill=BLUE, line=None, radius=0.24,
              paras=[{"text": "软件", "size": 15.5, "bold": True, "color": WHITE}])

    step_xs = [260, 650, 1040, 1430, 1820, 2210]
    step_labels = ["选题 / 资料", "写大纲", "逐页写内容", "模板 / 排版 / 配图", "校对 / 修改", "导出"]
    tool_labels = ["浏览器 / 搜索", "文档编辑器", "文档编辑器", "模板 / 图片工具", "预览 / 编辑器", "文件导出"]
    for i, x in enumerate(step_xs):
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(x, 105, 360, 220),
                  fill=SOFT_WHITE, line=HUMAN_LINE, line_w=1.0, radius=0.10,
                  paras=[{"text": step_labels[i], "size": 11.5, "bold": False,
                          "color": INK}])
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(x, 545, 360, 185),
                  fill=SOFT_WHITE, line=SOFT_BLUE_LINE, line_w=1.0, radius=0.10,
                  paras=[{"text": tool_labels[i], "size": 9.8, "color": INK}])

    for i, x in enumerate(step_xs):
        cx = x + 180
        p1 = m.point(cx, 329)
        p2 = m.point(cx, 541)
        add_arrow(slide, *p1, *p2, width=1.5, both=True)
        if i < len(step_xs) - 1:
            p1 = m.point(x + 366, 215)
            p2 = m.point(step_xs[i + 1] - 6, 215)
            add_arrow(slide, *p1, *p2, width=1.2)

    text_box = m.box(700, 865, 1400, 65)
    add_text(slide, *text_box,
             [{"text": "人与软件：直接操作，逐页修改", "size": 9.5, "bold": True,
               "color": MUTED, "align": "c"}],
             default_align="c", default_color=MUTED)


# ---------------------------------------------------------------------------
# Slide 4 - market PPT Agent paths vs this project
# ---------------------------------------------------------------------------
def rebuild_slide4(slide):
    m = take_picture(slide, 3000, 1120)

    # Left lane labels
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(50, 35, 420, 360),
              fill=LIGHT_GRAY, line=LIGHT_GRAY_LINE, line_w=1.0, radius=0.10,
              paras=[
                  {"text": "市场 PPT Agent", "size": 10.5, "bold": True,
                   "color": DARK_TEXT, "after": 2},
                  {"text": "（部分）", "size": 7.2, "color": MUTED, "after": 1},
                  {"text": "常见生成路径", "size": 7.2, "color": MUTED},
              ])
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(50, 445, 420, 445),
              fill=LIGHT_ORANGE, line=LIGHT_ORANGE_LINE, line_w=1.0, radius=0.10,
              paras=[
                  {"text": "本项目", "size": 10.5, "bold": True, "color": ORANGE_TEXT, "after": 0},
                  {"text": "PPT Agent", "size": 10.5, "bold": True, "color": ORANGE_TEXT, "after": 2},
                  {"text": "生成—编辑—导出", "size": 7.2, "color": ORANGE_TEXT},
              ])

    add_label(slide, m, 520, 30, 500, 34, "A · 单次生成", 8.0, color="5B6B7C", bold=True)
    add_label(slide, m, 520, 230, 700, 34, "B · 多智能体 / 渲染反馈", 8.0, color="5B6B7C", bold=True)

    # Market path A
    market_a = [
        (510, 78, 500, "输入需求", 9.6),
        (1090, 78, 980, "Agent 生成整份", 9.6),
        (2140, 78, 660, "导出", 9.6),
    ]
    for x, y, w, text, fs in market_a:
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(x, y, w, 130),
                  fill=SOFT_BLUE, line=SOFT_BLUE_LINE, line_w=1.0, radius=0.12,
                  paras=[{"text": text, "size": fs, "color": INK}])
    for i in range(len(market_a) - 1):
        x, _, w, _, _ = market_a[i]
        nx = market_a[i + 1][0]
        p1 = m.point(x + w + 6, 143)
        p2 = m.point(nx - 6, 143)
        add_arrow(slide, *p1, *p2, width=1.25)

    # Market path B
    market_b = [
        (510, 276, 430, "输入需求", 9.0),
        (1000, 276, 600, "并行 Agent / 研究", 9.0),
        (1660, 276, 600, "渲染 / 反馈", 9.0),
        (2320, 276, 480, "导出", 9.0),
    ]
    for x, y, w, text, fs in market_b:
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(x, y, w, 130),
                  fill=SOFT_BLUE, line=SOFT_BLUE_LINE, line_w=1.0, radius=0.12,
                  paras=[{"text": text, "size": fs, "color": INK}])
    for i in range(len(market_b) - 1):
        x, _, w, _, _ = market_b[i]
        nx = market_b[i + 1][0]
        p1 = m.point(x + w + 6, 341)
        p2 = m.point(nx - 6, 341)
        add_arrow(slide, *p1, *p2, width=1.25, both=(i == 1))

    # Project path
    our = [
        (510, 505, 280, "输入需求", SOFT_BLUE, SOFT_BLUE_LINE, INK),
        (830, 505, 380, "生成框架", SOFT_BLUE, SOFT_BLUE_LINE, INK),
        (1250, 505, 320, "用户确认", CARD_ORANGE, ORANGE, INK),
        (1610, 505, 380, "逐页生成", SOFT_BLUE, SOFT_BLUE_LINE, INK),
        (2030, 505, 340, "用户编辑", CARD_ORANGE, ORANGE, INK),
        (2410, 505, 440, "导出 HTML", NAVY, NAVY, WHITE),
    ]
    for x, y, w, text, fill, line, color in our:
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(x, y, w, 160),
                  fill=fill, line=line, line_w=1.0, radius=0.12,
                  paras=[{"text": text, "size": 9.3, "color": color}])
    for i in range(len(our) - 1):
        x, _, w, _, _, _, _ = our[i]
        nx = our[i + 1][0]
        p1 = m.point(x + w + 4, 585)
        p2 = m.point(nx - 4, 585)
        add_arrow(slide, *p1, *p2, width=1.25, both=(i in (1, 3)))

    # JSON Deck bar
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(510, 760, 2340, 150),
              fill=NAVY, line=NAVY, line_w=1.0, radius=0.12,
              paras=[
                  {"text": "JSON Deck · decks/<id>.json", "size": 10.5, "bold": True,
                   "color": WHITE, "after": 2},
                  {"text": "生成 / 编辑 / 导出共用同一份数据", "size": 7.6,
                   "color": "DCE7F5"},
              ])

    # Data arrows from the project blocks to JSON Deck
    for x, _, w, _, _, _, _ in [our[i] for i in (1, 3, 4, 5)]:
        cx = x + w / 2
        p1 = m.point(cx, 671)
        p2 = m.point(cx, 753)
        add_arrow(slide, *p1, *p2, width=1.25, both=True)

    # Legend
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(520, 984, 70, 36),
              fill=CARD_ORANGE, line=ORANGE, line_w=1.0, radius=0.25)
    add_label(slide, m, 610, 986, 700, 32, "橙色：用户参与的额外路径", 7.4, color=MUTED)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(1300, 984, 70, 36),
              fill=LEGEND_BLUE, line=SOFT_BLUE_LINE, line_w=1.0, radius=0.25)
    add_label(slide, m, 1390, 986, 600, 32, "灰蓝：Agent 生成 / 渲染", 7.4, color=MUTED)


# ---------------------------------------------------------------------------
# Slide 5 - mainline + user flow
# ---------------------------------------------------------------------------
def rebuild_slide5(slide):
    m = take_picture(slide, 1600, 1180)

    steps = [
        (55, "① 新建", "主题 / 章节数 / 初始样板", SOFT_WHITE, SOFT_BLUE_LINE),
        (275, "② 生成框架", "标题 / 章节 / 页面标题", SOFT_WHITE, SOFT_BLUE_LINE),
        (495, "③ 逐页生成", "全部 / 本节 / 生成此页", SOFT_WHITE, SOFT_BLUE_LINE),
        (715, "④ 编辑", "画布 / 对话 / 主题", LIGHT_ORANGE, ORANGE),
        (935, "⑤ 导出", "Reveal.js HTML", SOFT_WHITE, SOFT_BLUE_LINE),
    ]
    for y, title, sub, fill, line in steps:
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(70, y, 780, 160),
                  fill=fill, line=line, line_w=1.0, radius=0.12,
                  paras=[
                      {"text": title, "size": 10.4, "bold": True, "color": INK, "after": 1},
                      {"text": sub, "size": 8.2, "color": MUTED},
                  ])
    for i in range(len(steps) - 1):
        y = steps[i][0] + 160
        ny = steps[i + 1][0]
        p1 = m.point(460, y + 6)
        p2 = m.point(460, ny - 6)
        add_arrow(slide, *p1, *p2, width=1.25)

    # JSON Deck data bar
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, *m.box(1060, 55, 460, 1040),
              fill=NAVY, line=NAVY, line_w=1.0, radius=0.12)

    title_box = m.box(1085, 160, 410, 55)
    add_text(slide, *title_box,
             [{"text": "JSON Deck", "size": 13.0, "bold": True, "color": WHITE, "align": "c"}],
             default_align="c", default_color=WHITE)
    path_box = m.box(1085, 232, 410, 40)
    add_text(slide, *path_box,
             [{"text": "decks/<id>.json", "size": 8.3, "color": "DCE7F5", "align": "c"}],
             default_align="c", default_color="DCE7F5")
    label_box = m.box(1085, 305, 410, 38)
    add_text(slide, *label_box,
             [{"text": "Slide IR 当前实现", "size": 7.0, "color": "9FB3CC", "align": "c"}],
             default_align="c", default_color="9FB3CC")
    for j, line in enumerate(["章节", "页面 / 版式", "内容 / 备注", "主题令牌"]):
        y = 435 + j * 62
        field_box = m.box(1085, y, 410, 40)
        add_text(slide, *field_box,
                 [{"text": line, "size": 8.0, "bold": True, "color": WHITE, "align": "c"}],
                 default_align="c", default_color=WHITE)
    foot1 = m.box(1085, 835, 410, 38)
    add_text(slide, *foot1,
             [{"text": "生成 · 编辑", "size": 7.5, "color": "9FB3CC", "align": "c"}],
             default_align="c", default_color="9FB3CC")
    foot2 = m.box(1085, 885, 410, 38)
    add_text(slide, *foot2,
             [{"text": "· 导出共用", "size": 7.5, "color": "9FB3CC", "align": "c"}],
             default_align="c", default_color="9FB3CC")

    for i in range(len(steps)):
        y = steps[i][0]
        p1 = m.point(850 + 6, y + 80)
        p2 = m.point(1054, y + 80)
        add_arrow(slide, *p1, *p2, width=1.25, both=True)


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
prs = Presentation(SRC)
slides = list(prs.slides)
if len(slides) != 13:
    raise RuntimeError(f"expected 13 slides, found {len(slides)}")
rebuild_slide3(slides[2])
rebuild_slide4(slides[3])
rebuild_slide5(slides[4])
# The design slide's speaker notes referred to a "图片"; it is now a native diagram.
design_notes = slides[4].notes_slide.notes_text_frame.text
slides[4].notes_slide.notes_text_frame.text = design_notes.replace("左边图片", "左边图示")
prs.save(OUT)
print(f"Saved {OUT}")

# Quick structural verification.
check = Presentation(OUT)
pictures = []
for idx, slide in enumerate(check.slides, 1):
    for shape in slide.shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            pictures.append(idx)
            break
print("slides:", len(check.slides))
print("slides with pictures:", pictures)
for idx in (2, 3, 4):
    slide = list(check.slides)[idx]
    print(f"slide {idx + 1}: shapes={len(slide.shapes)}")
