# -*- coding: utf-8 -*-
"""Render a deck JSON to an editable PowerPoint (.pptx) file.

The renderer maps the same JSON Deck used by the web editor and the HTML
exporter into native PowerPoint text boxes, shapes and tables.  It is kept
separate from the stdlib-only HTML renderer so python-pptx is only required
when a PPTX export is actually requested.
"""
from __future__ import annotations

from datetime import datetime
from io import BytesIO
import math
import re

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt


SLIDE_W = 13.333
SLIDE_H = 7.5
LEFT = 0.67
RIGHT = 0.67
CONTENT_W = SLIDE_W - LEFT - RIGHT

DEFAULT_TOKENS = {
    "bg": "FFFFFF",
    "fg": "1B2A3A",
    "primary": "1F4E79",
    "accent": "E67E22",
    "muted": "6B7A8C",
    "font": "Microsoft YaHei, sans-serif",
}

ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
ANCHOR = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}


# ---------------------------------------------------------------------------
# Color and font helpers
# ---------------------------------------------------------------------------
def _hex_to_rgb(value, fallback):
    text = str(value or fallback).strip().lstrip("#")
    if re.fullmatch(r"[0-9a-fA-F]{3}", text):
        text = "".join(ch * 2 for ch in text)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", text):
        text = fallback.lstrip("#")
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def _rgb(triple) -> RGBColor:
    return RGBColor(*triple)


def _blend(a, b, t):
    return tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))


def _brightness(triple):
    return (0.299 * triple[0] + 0.587 * triple[1] + 0.114 * triple[2]) / 255


def _on_color(triple):
    """A readable foreground on a filled color."""
    return (255, 255, 255) if _brightness(triple) < 0.62 else (15, 23, 42)


def _font_pair(raw):
    names = []
    for part in str(raw or DEFAULT_TOKENS["font"]).split(","):
        name = part.strip().strip("'\"")
        if not name:
            continue
        if name.lower() in {"sans-serif", "serif", "monospace", "system-ui"}:
            continue
        names.append(name)
    latin = names[0] if names else "Microsoft YaHei"
    aliases = {
        "PingFang SC": "Microsoft YaHei",
        "Songti SC": "SimSun",
    }
    ea_candidates = [
        "Microsoft YaHei", "微软雅黑", "PingFang SC", "SimSun", "宋体",
        "Songti SC", "Noto Sans SC", "Noto Sans CJK SC", "黑体",
    ]
    east = next((name for name in names if name in ea_candidates), None)
    if east is None:
        lowered = str(raw or "").lower()
        is_serif = ("serif" in lowered or "georgia" in lowered or "times" in lowered)
        east = "SimSun" if is_serif and "sans-serif" not in lowered else "Microsoft YaHei"
    return latin, aliases.get(east, east)


def _style_run(run, size, bold, color, latin, east):
    run.font.size = Pt(size)
    run.font.bold = bool(bold)
    run.font.color.rgb = _rgb(color)
    run.font.name = latin
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        node = rpr.find(qn(tag))
        if node is None:
            node = rpr.makeelement(qn(tag), {})
            rpr.append(node)
        node.set("typeface", east)


class Theme:
    def __init__(self, deck):
        raw = deck.get("tokens") or {}
        self.bg = _hex_to_rgb(raw.get("bg"), DEFAULT_TOKENS["bg"])
        self.fg = _hex_to_rgb(raw.get("fg"), DEFAULT_TOKENS["fg"])
        self.primary = _hex_to_rgb(raw.get("primary"), DEFAULT_TOKENS["primary"])
        self.accent = _hex_to_rgb(raw.get("accent"), DEFAULT_TOKENS["accent"])
        self.muted = _hex_to_rgb(raw.get("muted"), DEFAULT_TOKENS["muted"])
        self.latin, self.east = _font_pair(raw.get("font", DEFAULT_TOKENS["font"]))
        self.card = _blend(self.bg, self.fg, 0.09)
        self.line = _blend(self.bg, self.muted, 0.38)
        self.on_primary = _on_color(self.primary)
        self.on_accent = _on_color(self.accent)

    def font(self, run, size, bold=False, color=None):
        _style_run(run, size, bold, color or self.fg, self.latin, self.east)


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------
def _set_slide_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(color)


def _shape(slide, kind, x, y, w, h, fill=None, line=None, line_w=0.75,
           radius=None, shadow=False):
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.shadow.inherit = False
    if fill is not None:
        shape.fill.solid()
        shape.fill.fore_color.rgb = _rgb(fill)
    else:
        shape.fill.background()
    if line is not None:
        shape.line.color.rgb = _rgb(line)
        shape.line.width = Pt(line_w)
    else:
        shape.line.fill.background()
    if radius is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        shape.adjustments[0] = radius
    return shape


def _rect(slide, x, y, w, h, fill):
    return _shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, fill=fill)


def _textbox(slide, theme, x, y, w, h, paras, anchor="t", margins=(0, 0, 0, 0)):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = (
        Inches(v) for v in margins
    )
    tf.vertical_anchor = ANCHOR.get(anchor, MSO_ANCHOR.TOP)
    for i, spec in enumerate(paras):
        if isinstance(spec, str):
            spec = {"text": spec}
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ALIGN.get(spec.get("align", "l"), PP_ALIGN.LEFT)
        p.line_spacing = spec.get("line_spacing", 1.15)
        if spec.get("space_after") is not None:
            p.space_after = Pt(spec["space_after"])
        if spec.get("space_before") is not None:
            p.space_before = Pt(spec["space_before"])
        if spec.get("indent") is not None:
            ppr = p._p.get_or_add_pPr()
            margin = Inches(spec["indent"]).emu
            ppr.set("marL", str(margin))
            ppr.set("indent", str(-margin))
        runs = spec.get("runs")
        if runs is None:
            runs = [{"text": spec.get("text", "")}]
        for rs in runs:
            run = p.add_run()
            run.text = str(rs.get("text", ""))
            theme.font(
                run,
                size=rs.get("size", spec.get("size", 16)),
                bold=rs.get("bold", spec.get("bold", False)),
                color=rs.get("color", spec.get("color", theme.fg)),
            )
    return box


def _placeholder(slide, theme, body_top, body_h, message=None):
    message = message or "点击“生成此页”，或直接双击标题开始写。"
    _textbox(slide, theme, LEFT + 0.2, body_top + 0.2, CONTENT_W - 0.4, body_h - 0.4,
             [{"text": message, "size": 16, "color": theme.muted, "align": "c"}], anchor="m")


def _bullets(slide, theme, x, y, w, h, items, size=17, after=9):
    items = [str(it).strip() for it in (items or []) if str(it).strip()]
    if not items:
        return False
    total = sum(len(it) for it in items)
    if len(items) > 8 or total > 420:
        size = min(size, 14.5)
    paras = []
    for item in items:
        paras.append({
            "runs": [
                {"text": "•  ", "size": size, "bold": True, "color": theme.accent},
                {"text": item, "size": size, "color": theme.fg},
            ],
            "line_spacing": 1.18,
            "space_after": after,
            "indent": 0.28,
        })
    _textbox(slide, theme, x, y, w, h, paras)
    return True


# ---------------------------------------------------------------------------
# Layout renderers
# ---------------------------------------------------------------------------
def _render_bullets(slide, theme, slide_data, body_top, body_h):
    content = slide_data.get("content") or {}
    items = content.get("bullets") or []
    if not _bullets(slide, theme, LEFT + 0.26, body_top + 0.08, min(10.95, CONTENT_W - 0.26),
                    body_h - 0.1, items):
        _placeholder(slide, theme, body_top, body_h)


def _render_two_col(slide, theme, slide_data, body_top, body_h):
    c = slide_data.get("content") or {}
    left_items = c.get("left") or []
    right_items = c.get("right") or []
    if not left_items and not right_items:
        _placeholder(slide, theme, body_top, body_h)
        return
    gap = 0.42
    w = (CONTENT_W - gap) / 2
    y = body_top + 0.08
    h = body_h - 0.12
    for idx, (head, items) in enumerate([
        (c.get("left_head") or "现状", left_items),
        (c.get("right_head") or "改进", right_items),
    ]):
        x = LEFT + idx * (w + gap)
        _textbox(slide, theme, x + 0.12, y, w - 0.24, 0.42,
                 [{"text": head, "size": 17.5, "bold": True, "color": theme.primary}])
        _rect(slide, x + 0.12, y + 0.48, 0.8, 0.04, theme.accent)
        _bullets(slide, theme, x + 0.06, y + 0.66, w - 0.12, h - 0.78,
                 items, size=15, after=8)


def _render_timeline(slide, theme, slide_data, body_top, body_h):
    items = (slide_data.get("content") or {}).get("items") or []
    if not items:
        _placeholder(slide, theme, body_top, body_h)
        return
    n = len(items)
    gap = 0.18
    row_h = min(0.82, (body_h - 0.25 - gap * max(0, n - 1)) / max(n, 1))
    start = body_top + 0.16
    for i, item in enumerate(items):
        y = start + i * (row_h + gap)
        _textbox(slide, theme, LEFT + 0.1, y, 1.5, row_h,
                 [{"text": str(item.get("year", "")), "size": 16, "bold": True,
                   "color": theme.accent}], anchor="m")
        _textbox(slide, theme, LEFT + 1.75, y, CONTENT_W - 1.75, row_h,
                 [{"text": str(item.get("text", "")), "size": 15.5,
                   "color": theme.fg, "line_spacing": 1.15}], anchor="m")


def _render_stats(slide, theme, slide_data, body_top, body_h):
    stats = (slide_data.get("content") or {}).get("stats") or []
    if not stats:
        _placeholder(slide, theme, body_top, body_h)
        return
    n = len(stats)
    cols = min(n, 4)
    rows = math.ceil(n / cols)
    gap = 0.24
    usable = min(CONTENT_W, cols * 3.9 + gap * (cols - 1))
    x0 = LEFT + (CONTENT_W - usable) / 2
    card_w = (usable - gap * (cols - 1)) / cols
    card_h = min(2.05, (body_h - 0.2 - gap * (rows - 1)) / rows)
    total = rows * card_h + gap * (rows - 1)
    y0 = body_top + 0.28
    for i, st in enumerate(stats):
        r, c = divmod(i, cols)
        x = x0 + c * (card_w + gap)
        y = y0 + r * (card_h + gap)
        _shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, card_w, card_h,
               fill=theme.card, line=theme.line, line_w=0.75, radius=0.09)
        _textbox(slide, theme, x + 0.12, y + card_h * 0.16, card_w - 0.24, card_h * 0.46,
                 [{"text": str(st.get("num", "")), "size": 34, "bold": True,
                   "color": theme.accent, "align": "c"}], anchor="m")
        _textbox(slide, theme, x + 0.12, y + card_h * 0.62, card_w - 0.24, card_h * 0.3,
                 [{"text": str(st.get("label", "")), "size": 12.5,
                   "color": theme.muted, "align": "c", "line_spacing": 1.1}], anchor="m")


def _render_cards(slide, theme, slide_data, body_top, body_h):
    cards = (slide_data.get("content") or {}).get("cards") or []
    if not cards:
        _placeholder(slide, theme, body_top, body_h)
        return
    n = len(cards)
    cols = min(n, 4)
    rows = math.ceil(n / cols)
    gap = 0.22
    card_w = (CONTENT_W - gap * (cols - 1)) / cols
    chars_per_line = max(10, int((card_w - 0.36) / 0.19))
    max_lines = 1
    for card in cards:
        text_len = len(str(card.get("text", "")))
        max_lines = max(max_lines, math.ceil(text_len / chars_per_line))
    card_h = min(3.2, max(1.8, 1.15 + max_lines * 0.27))
    card_h = min(card_h, (body_h - 0.15 - gap * (rows - 1)) / rows)
    y0 = body_top + 0.22
    for i, card in enumerate(cards):
        r, c = divmod(i, cols)
        x = LEFT + c * (card_w + gap)
        y = y0 + r * (card_h + gap)
        _shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, card_w, card_h,
               fill=theme.card, line=theme.line, line_w=0.75, radius=0.07)
        _textbox(slide, theme, x + 0.2, y + 0.18, card_w - 0.4, card_h * 0.3,
                 [{"text": str(card.get("head", "")), "size": 15, "bold": True,
                   "color": theme.primary, "line_spacing": 1.1}])
        _textbox(slide, theme, x + 0.2, y + 0.66, card_w - 0.4, card_h - 0.78,
                 [{"text": str(card.get("text", "")), "size": 13.2,
                   "color": theme.fg, "line_spacing": 1.22}])


def _render_flow(slide, theme, slide_data, body_top, body_h):
    steps = [str(s) for s in ((slide_data.get("content") or {}).get("steps") or []) if str(s).strip()]
    if not steps:
        _placeholder(slide, theme, body_top, body_h)
        return
    n = len(steps)
    per_row = n if n <= 6 else 5
    rows = math.ceil(n / per_row)
    gap_y = 0.28
    box_h = 0.82
    y0 = body_top + 0.35
    arrow_gap = 0.42
    for row in range(rows):
        chunk = steps[row * per_row:(row + 1) * per_row]
        if not chunk:
            continue
        k = len(chunk)
        box_w = (CONTENT_W - arrow_gap * max(0, k - 1)) / k
        y = y0 + row * (box_h + gap_y)
        for j, step in enumerate(chunk):
            x = LEFT + j * (box_w + arrow_gap)
            _shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, box_w, box_h,
                   fill=theme.card, line=theme.line, line_w=0.5, radius=0.08)
            _textbox(slide, theme, x + 0.12, y + 0.03, box_w - 0.24, box_h - 0.06,
                     [{"text": step, "size": 14.5, "bold": True, "color": theme.fg,
                       "align": "c", "line_spacing": 1.12}], anchor="m")
            if j < k - 1:
                _textbox(slide, theme, x + box_w, y, arrow_gap, box_h,
                         [{"text": "→", "size": 18, "bold": True,
                           "color": theme.accent, "align": "c"}], anchor="m")


def _render_quote(slide, theme, slide_data, body_top, body_h):
    c = slide_data.get("content") or {}
    quote = str(c.get("quote") or "").strip()
    source = str(c.get("source") or "").strip()
    if not quote:
        _placeholder(slide, theme, body_top, body_h)
        return
    y = body_top + 0.3
    h = min(body_h - 0.5, 3.6)
    _shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, LEFT + 0.25, y, CONTENT_W - 0.5, h,
           fill=theme.card, line=theme.line, line_w=0.75, radius=0.04)
    _rect(slide, LEFT + 0.25, y, 0.08, h, theme.accent)
    _textbox(slide, theme, LEFT + 0.7, y + 0.35, CONTENT_W - 1.35, h - 1.3,
             [{"text": f"“{quote}”", "size": 24, "color": theme.fg,
               "line_spacing": 1.4}], anchor="m")
    if source:
        _textbox(slide, theme, LEFT + 0.7, y + h - 0.72, CONTENT_W - 1.35, 0.34,
                 [{"text": f"—— {source}", "size": 12.5, "color": theme.muted, "align": "r"}])


def _render_table(slide, theme, slide_data, body_top, body_h):
    c = slide_data.get("content") or {}
    headers = [str(x) for x in (c.get("headers") or [])]
    rows = c.get("rows") or []
    if not headers and not rows:
        _placeholder(slide, theme, body_top, body_h)
        return
    n_cols = max([len(headers)] + [len(r) for r in rows if isinstance(r, list)] + [1])
    data = [headers] + [[str(x) for x in r] for r in rows if isinstance(r, list)]
    while len(data[0]) < n_cols:
        data[0].append("")
    for r in data[1:]:
        while len(r) < n_cols:
            r.append("")
    n_rows = len(data)
    if n_rows <= 5 and n_cols <= 4:
        size = 13.5
    elif n_rows <= 8:
        size = 11.5
    else:
        size = 10
    row_h = min(0.56, (body_h - 0.15) / max(n_rows, 1))
    table_h = row_h * n_rows
    y = body_top + 0.1
    table_shape = slide.shapes.add_table(n_rows, n_cols, Inches(LEFT), Inches(y),
                                         Inches(CONTENT_W), Inches(table_h))
    table = table_shape.table
    for col in table.columns:
        col.width = Inches(CONTENT_W / n_cols)
    for row in table.rows:
        row.height = Inches(row_h)
    for r, row_data in enumerate(data):
        for cidx, text in enumerate(row_data):
            cell = table.cell(r, cidx)
            cell.margin_left = Inches(0.1)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r == 0:
                cell.fill.fore_color.rgb = _rgb(theme.primary)
                color = theme.on_primary
                bold = True
            else:
                cell.fill.fore_color.rgb = _rgb(theme.card if r % 2 == 0 else theme.bg)
                color = theme.fg
                bold = False
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if cidx == 0 else PP_ALIGN.CENTER
            p.line_spacing = 1.05
            run = p.add_run()
            run.text = text
            theme.font(run, size=size, bold=bold, color=color)


def _render_image_text(slide, theme, slide_data, body_top, body_h):
    c = slide_data.get("content") or {}
    bullets = c.get("bullets") or []
    query = c.get("image_query") or slide_data.get("title") or ""
    if not bullets and not query:
        _placeholder(slide, theme, body_top, body_h)
        return
    _bullets(slide, theme, LEFT + 0.22, body_top + 0.15, CONTENT_W * 0.48,
             body_h - 0.25, bullets, size=15.5, after=8)
    px = LEFT + CONTENT_W * 0.54
    pw = CONTENT_W * 0.46
    _shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, px, body_top + 0.08, pw, body_h - 0.16,
           fill=theme.primary, line=None, radius=0.05)
    _textbox(slide, theme, px + 0.2, body_top + 0.3, pw - 0.4, 0.5,
             [{"text": "配图占位", "size": 18, "bold": True, "color": theme.on_primary,
               "align": "c"}], anchor="m")
    _textbox(slide, theme, px + 0.2, body_top + 0.9, pw - 0.4, body_h - 1.2,
             [{"text": str(query), "size": 12, "color": theme.on_primary,
               "align": "c", "line_spacing": 1.2}], anchor="t")


LAYOUT_RENDERERS = {
    "bullets": _render_bullets,
    "two_col": _render_two_col,
    "timeline": _render_timeline,
    "stats": _render_stats,
    "cards": _render_cards,
    "flow": _render_flow,
    "quote": _render_quote,
    "table": _render_table,
    "image_text": _render_image_text,
}


# ---------------------------------------------------------------------------
# Slide and deck rendering
# ---------------------------------------------------------------------------
def _render_cover(prs, deck, theme):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme.bg)
    title = str(deck.get("title") or "演示文稿").strip()
    subtitle = str(deck.get("subtitle") or "").strip()
    title_size = 46 if len(title) <= 18 else 40 if len(title) <= 28 else 34
    title_lines = max(1, math.ceil(len(title) / (14 if title_size >= 40 else 17)))
    title_h = title_lines * title_size * 1.18 / 72 + 0.12
    _textbox(slide, theme, 0.8, 1.85, 11.7, 0.3,
             [{"text": "PRESENTATION", "size": 10, "bold": True,
               "color": theme.accent}])
    _textbox(slide, theme, 0.75, 2.18, 11.8, title_h,
             [{"text": title, "size": title_size, "bold": True,
               "color": theme.primary, "line_spacing": 1.12}])
    y = 2.18 + title_h + 0.22
    _rect(slide, 0.8, y, 1.1, 0.05, theme.accent)
    y += 0.25
    if subtitle:
        _textbox(slide, theme, 0.8, y, 11.5, 0.5,
                 [{"text": subtitle, "size": 20, "color": theme.muted}])
        y += 0.65
    _textbox(slide, theme, 0.8, y, 11.0, 0.35,
             [{"text": f"MajorAgent · {datetime.now().strftime('%Y 年 %m 月')}",
               "size": 11, "color": theme.muted}])
    return slide


def _title_metrics(title):
    length = len(title)
    if length <= 25:
        size = 28
        lines = 1
    elif length <= 38:
        size = 24
        lines = 2
    else:
        size = 21
        lines = 2 if length <= 55 else 3
    title_h = lines * size * 1.18 / 72 + 0.1
    return size, title_h


def _render_slide(prs, deck, slide_data, index, theme):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, theme.bg)
    side = 0.67
    title = str(slide_data.get("title") or "未命名页面").strip()
    section = next(
        (str(s.get("title", "")) for s in (deck.get("sections") or [])
         if s.get("id") == slide_data.get("section_id")),
        "",
    )
    if section:
        _textbox(slide, theme, side + 0.1, 0.36, 8.0, 0.3,
                 [{"text": section, "size": 10, "color": theme.muted}])
    _textbox(slide, theme, SLIDE_W - side - 1.2, 0.36, 1.2, 0.3,
             [{"text": f"{index:02d}", "size": 10, "color": theme.muted, "align": "r"}])
    title_size, title_h = _title_metrics(title)
    _textbox(slide, theme, side, 0.68, CONTENT_W, title_h,
             [{"text": title, "size": title_size, "bold": True,
               "color": theme.primary, "line_spacing": 1.13}])
    accent_y = 0.68 + title_h + 0.09
    _rect(slide, side, accent_y, 0.85, 0.055, theme.accent)
    _rect(slide, side, accent_y + 0.03, CONTENT_W, 0.008, theme.line)
    body_top = accent_y + 0.28
    body_h = 6.95 - body_top

    layout = slide_data.get("layout", "bullets")
    renderer = LAYOUT_RENDERERS.get(layout, _render_bullets)
    renderer(slide, theme, slide_data, body_top, body_h)

    notes = str(slide_data.get("notes") or "").strip()
    if notes:
        slide.notes_slide.notes_text_frame.text = notes
    return slide


def render_pptx(deck: dict) -> bytes:
    """Return an editable PPTX for a JSON Deck as bytes."""
    deck = deck if isinstance(deck, dict) else {}
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    theme = Theme(deck)
    _render_cover(prs, deck, theme)
    for i, slide_data in enumerate(deck.get("slides") or [], 1):
        _render_slide(prs, deck, slide_data if isinstance(slide_data, dict) else {}, i, theme)
    prs.core_properties.title = str(deck.get("title") or "演示文稿")
    prs.core_properties.subject = "MajorAgent Studio export"
    out = BytesIO()
    prs.save(out)
    return out.getvalue()
