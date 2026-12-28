# -*- coding: utf-8 -*-
"""Convert the report Markdown to a styled Word document."""
from pathlib import Path
import re

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
MD_PATH = ROOT / "MajorAgent_项目汇报文章.md"
DOCX_PATH = ROOT / "MajorAgent_项目汇报文章.docx"

INK = "1B2A3A"
NAVY = "17324D"
MUTED = "6B7A8C"

BODY_CN = "宋体"
BODY_EN = "Times New Roman"
HEAD_CN = "微软雅黑"
HEAD_EN = "Microsoft YaHei"

doc = Document()
section = doc.sections[0]
section.page_width = Cm(21)
section.page_height = Cm(29.7)
section.top_margin = Cm(2.4)
section.bottom_margin = Cm(2.3)
section.left_margin = Cm(2.5)
section.right_margin = Cm(2.5)

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
def set_style_fonts(style, ascii_font, east_font, size, bold=False, color=None):
    style.font.name = ascii_font
    style.font.size = Pt(size)
    style.font.bold = bold
    if color:
        style.font.color.rgb = RGBColor.from_string(color)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(attr), ascii_font)
    rfonts.set(qn("w:eastAsia"), east_font)


normal = doc.styles["Normal"]
set_style_fonts(normal, BODY_EN, BODY_CN, 10.5, color=INK)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(3)

title_style = doc.styles["Title"]
set_style_fonts(title_style, HEAD_EN, HEAD_CN, 20, bold=True, color=INK)
title_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
title_style.paragraph_format.space_before = Pt(6)
title_style.paragraph_format.space_after = Pt(6)
title_style.paragraph_format.line_spacing = 1.15

h1 = doc.styles["Heading 1"]
set_style_fonts(h1, HEAD_EN, HEAD_CN, 16, bold=True, color=NAVY)
h1.paragraph_format.space_before = Pt(18)
h1.paragraph_format.space_after = Pt(8)
h1.paragraph_format.line_spacing = 1.2
h1.paragraph_format.keep_with_next = True

h2 = doc.styles["Heading 2"]
set_style_fonts(h2, HEAD_EN, HEAD_CN, 13, bold=True, color=INK)
h2.paragraph_format.space_before = Pt(11)
h2.paragraph_format.space_after = Pt(5)
h2.paragraph_format.line_spacing = 1.2
h2.paragraph_format.keep_with_next = True


def set_run(run, text, size=10.5, bold=False, color=INK, ascii_font=BODY_EN, east_font=BODY_CN):
    run.text = text
    run.font.name = ascii_font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(attr), ascii_font)
    rfonts.set(qn("w:eastAsia"), east_font)
    return run


INLINE_RE = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")


def add_inline(paragraph, text, size=10.5, color=INK, bold=False, ascii_font=BODY_EN, east_font=BODY_CN):
    for part in INLINE_RE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) >= 4:
            set_run(paragraph.add_run(), part[2:-2], size=size, bold=True,
                    color=color, ascii_font=ascii_font, east_font=east_font)
        elif part.startswith("`") and part.endswith("`") and len(part) >= 2:
            set_run(paragraph.add_run(), part[1:-1], size=size - 1.0, bold=False,
                    color="1F4E79", ascii_font="Consolas", east_font="Consolas")
        else:
            set_run(paragraph.add_run(), part, size=size, bold=bold,
                    color=color, ascii_font=ascii_font, east_font=east_font)


def add_body(text, indent=True):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(3)
    if indent:
        pf.first_line_indent = Cm(0.74)
    add_inline(p, text)
    return p


def add_bullet(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.74)
    pf.first_line_indent = Cm(-0.37)
    pf.line_spacing = 1.4
    pf.space_after = Pt(2)
    set_run(p.add_run(), "• ", size=10.5, bold=False, color=INK)
    add_inline(p, text)
    return p


def add_caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.2
    pf.keep_with_next = True
    add_inline(p, text, size=9.5)
    return p


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    trPr.append(header)


def table_widths(header):
    if header and header[0] == "主题":
        return [3.2, 12.8]
    if header and header[0] == "层级":
        return [2.6, 7.4, 6.0]
    if header and header[0] == "版式标识":
        return [2.5, 2.8, 10.7]
    if header and header[0] == "接口类别":
        return [3.0, 7.6, 5.4]
    n = len(header)
    return [16.0 / n] * n


def add_table(rows):
    header = rows[0]
    body_rows = rows[1:]
    table = doc.add_table(rows=1 + len(body_rows), cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = table_widths(header)
    for idx, width in enumerate(widths):
        table.columns[idx].width = Cm(width)
    # header
    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(header):
        cell = hdr_cells[idx]
        cell.width = Cm(widths[idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        shade_cell(cell, "17324D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        add_inline(p, text, size=9, color="FFFFFF", bold=True)
    repeat_header(table.rows[0])
    # body rows
    for r_idx, row_data in enumerate(body_rows, start=1):
        cells = table.rows[r_idx].cells
        fill = "F7FAFD" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, text in enumerate(row_data):
            cell = cells[c_idx]
            cell.width = Cm(widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            shade_cell(cell, fill)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.15
            add_inline(p, text, size=9)
    # small spacing after the table
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(0)
    spacer.paragraph_format.line_spacing = 1.0
    set_run(spacer.add_run(), "", size=3)
    return table


def add_field(paragraph, instr, label_before="", label_after=""):
    if label_before:
        set_run(paragraph.add_run(), label_before, size=8.5, color=MUTED)
    run = paragraph.add_run()
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor.from_string(MUTED)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = f" {instr} "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text_el = OxmlElement("w:t")
    text_el.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr_el)
    run._r.append(fld_sep)
    run._r.append(text_el)
    run._r.append(fld_end)
    if label_after:
        set_run(paragraph.add_run(), label_after, size=8.5, color=MUTED)


# ---------------------------------------------------------------------------
# Read Markdown and add title block
# ---------------------------------------------------------------------------
raw_lines = MD_PATH.read_text(encoding="utf-8").splitlines()
nonempty = [(i, line.strip()) for i, line in enumerate(raw_lines) if line.strip()]
title_idx, title_line = nonempty[0]
assert title_line.startswith("# "), title_line
title_text = title_line[2:].strip()

p_title = doc.add_paragraph(style="Title")
add_inline(p_title, title_text, size=20, color=INK, bold=True, ascii_font=HEAD_EN, east_font=HEAD_CN)

cursor = title_idx + 1
remaining = raw_lines[cursor:]
# subtitle = first non-empty after title; meta = next non-empty after subtitle
nonempty_rest = [line.strip() for line in remaining if line.strip()]
subtitle_line = nonempty_rest[0]
meta_line = nonempty_rest[1]

p_sub = doc.add_paragraph()
p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_sub.paragraph_format.space_before = Pt(1)
p_sub.paragraph_format.space_after = Pt(4)
p_sub.paragraph_format.line_spacing = 1.2
subtitle_text = subtitle_line.strip("*").strip()
add_inline(p_sub, subtitle_text, size=14, color=NAVY, bold=True, ascii_font=HEAD_EN, east_font=HEAD_CN)

p_meta = doc.add_paragraph()
p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_meta.paragraph_format.space_before = Pt(0)
p_meta.paragraph_format.space_after = Pt(10)
p_meta.paragraph_format.line_spacing = 1.2
add_inline(p_meta, meta_line, size=10.5, color=MUTED)

# Find where the regular body starts (after the two metadata lines)
seen_sub = False
seen_meta = False
start_index = 0
for idx, line in enumerate(raw_lines):
    if idx <= title_idx:
        continue
    if not line.strip():
        continue
    if not seen_sub:
        seen_sub = True
        continue
    if not seen_meta:
        seen_meta = True
        start_index = idx + 1
        break

body_lines = raw_lines[start_index:]

# ---------------------------------------------------------------------------
# Parse body blocks
# ---------------------------------------------------------------------------
i = 0
n = len(body_lines)
while i < n:
    line = body_lines[i].rstrip()
    if not line.strip():
        i += 1
        continue
    stripped = line.strip()

    if stripped.startswith("## "):
        p = doc.add_paragraph(style="Heading 1")
        add_inline(p, stripped[3:], size=16, color=NAVY, bold=True, ascii_font=HEAD_EN, east_font=HEAD_CN)
        i += 1
        continue
    if stripped.startswith("### "):
        p = doc.add_paragraph(style="Heading 2")
        add_inline(p, stripped[4:], size=13, color=INK, bold=True, ascii_font=HEAD_EN, east_font=HEAD_CN)
        i += 1
        continue
    if stripped.startswith("|"):
        # Collect the table block
        table_lines = []
        while i < n and body_lines[i].strip().startswith("|"):
            table_lines.append(body_lines[i].strip())
            i += 1
        rows = []
        for row in table_lines:
            cells = [c.strip() for c in row.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells):
                continue
            rows.append(cells)
        if rows:
            add_table(rows)
        continue
    if stripped.startswith("- "):
        while i < n and body_lines[i].strip().startswith("- "):
            add_bullet(body_lines[i].strip()[2:].strip())
            i += 1
        continue
    # Paragraph or table caption
    para_lines = [stripped]
    i += 1
    while i < n:
        nxt = body_lines[i].rstrip()
        if not nxt.strip():
            break
        if nxt.strip().startswith(("## ", "### ", "|", "- ")):
            break
        para_lines.append(nxt.strip())
        i += 1
    text = "".join(para_lines)
    if re.match(r"^\*\*表\d", text):
        add_caption(text)
    elif text.startswith("---"):
        continue
    else:
        add_body(text)

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
footer = section.footer
footer_p = footer.paragraphs[0]
footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer_p.paragraph_format.space_before = Pt(2)
footer_p.paragraph_format.space_after = Pt(0)
add_field(footer_p, "PAGE", label_before="— ", label_after=" —")
footer_p.add_run().text = ""
# second field for total pages
set_run(footer_p.add_run(), "   共 ", size=8.5, color=MUTED)
add_field(footer_p, "NUMPAGES")
set_run(footer_p.add_run(), " 页", size=8.5, color=MUTED)

doc.core_properties.title = "MajorAgent：面向非专业用户的实时可编辑演示文稿生成系统"
doc.core_properties.subject = "创新实践III项目汇报"
doc.core_properties.author = "王厚哲"

doc.save(str(DOCX_PATH))
print(f"Saved {DOCX_PATH}")
