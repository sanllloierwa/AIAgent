# -*- coding: utf-8 -*-
"""把受控子集的 Markdown 转换为中文开题报告 DOCX。

支持：#/##/### 标题、普通段落、- 列表、管道表格、围栏代码、
{{FIG:path|caption|width}}、{{TCAP:caption}}、{{TW:w1,w2,...}}、
{{PAGEBREAK}}、{{COVER}}、{{TOCHEAD}}、{{TOC}}、{{EQ:text}}、> 提示块。
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import date

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import (WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT,
                             WD_ROW_HEIGHT_RULE)
from docx.enum.text import (WD_ALIGN_PARAGRAPH, WD_LINE_SPACING,
                            WD_TAB_ALIGNMENT, WD_TAB_LEADER)
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

# ----------------------------- 版式常量 -----------------------------
BODY_CN = "宋体"
BODY_EN = "Times New Roman"
HEAD_CN = "黑体"
KAI_CN = "楷体"
CODE_FONT = "Consolas"

NAVY = RGBColor(0x1F, 0x4E, 0x79)
DARK = RGBColor(0x1B, 0x2A, 0x3A)
GRAY = RGBColor(0x5B, 0x6B, 0x7C)
LIGHT_GRAY = RGBColor(0x8A, 0x98, 0xA8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

CONTENT_W = 15.2  # cm
BODY_SIZE = 12  # 小四
TABLE_SIZE = 10.5  # 五号
CAPTION_SIZE = 10.5

INLINE_RE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\[\d+(?:\s*[-,，]\s*\d+)*\])")
REF_RE = re.compile(r"^\[(\d+)\]")


# ----------------------------- 低层工具 -----------------------------
def _set_run_font(run, cn=BODY_CN, en=BODY_EN, size=BODY_SIZE,
                  bold=False, italic=False, color=None):
    run.font.name = en
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)


def _set_style_font(style, cn, en, size, bold=False, color=None):
    style.font.name = en
    style.font.size = Pt(size)
    style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)


def _shade(element_pr, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element_pr.append(shd)


def _para_border(paragraph, color="1F4E79", sz=8, edge="bottom"):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = pPr.find(qn("w:pBdr"))
    if pBdr is None:
        pBdr = OxmlElement("w:pBdr")
        pPr.append(pBdr)
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(sz))
    el.set(qn("w:space"), "4")
    el.set(qn("w:color"), color)
    pBdr.append(el)


def _set_cell_border(cell, edge="bottom", color="5B6B7C", sz=6):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(sz))
    el.set(qn("w:space"), "0")
    el.set(qn("w:color"), color)
    borders.append(el)


def _set_cell_margins(cell, top=40, bottom=40, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = tcPr.find(qn("w:tcMar"))
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for side, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)


def _table_borders(table, color="BFCEDD", sz=4):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def _table_width(table, widths_cm):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblW"))
    if old is not None:
        tblPr.remove(old)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(int(sum(widths_cm) * 567)))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    # 固定表格布局，并显式写入 gridCol 宽度；否则 LibreOffice/Word
    # 会按内容自动分配列宽，导致窄列被撑高、宽列被压扁。
    old_layout = tblPr.find(qn("w:tblLayout"))
    if old_layout is not None:
        tblPr.remove(old_layout)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    grid = table._tbl.tblGrid
    for col, w in zip(grid.findall(qn("w:gridCol")), widths_cm):
        col.set(qn("w:w"), str(int(round(w * 567))))


def _table_no_borders(table):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        el.set(qn("w:sz"), "0")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        borders.append(el)
    tblPr.append(borders)


def _keep_table_together(table):
    """让较短表格尽量不跨页：除末行外，所有单元格段落 keep-with-next。"""
    rows = table.rows
    for row in rows[:-1]:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next = True


def _repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def _cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    trPr.append(el)


# ----------------------------- 构建器 -----------------------------
class ProposalBuilder:
    def __init__(self, md_path, out_path, header_text="毕业设计（论文）开题报告",
                 different_first_page=True):
        self.md_path = os.path.abspath(md_path)
        self.base_dir = os.path.dirname(self.md_path)
        self.out_path = out_path
        self.header_text = header_text
        self.different_first_page = different_first_page
        self.doc = Document()
        self._pending_widths = None
        toc_path = os.path.join(self.base_dir, "toc_entries.json")
        self.toc_entries = None
        if os.path.exists(toc_path):
            with open(toc_path, "r", encoding="utf-8") as f:
                self.toc_entries = json.load(f)
        self._setup_document()
        self._setup_section()
        self._setup_header_footer()

    # ---------- 文档级设置 ----------
    def _setup_document(self):
        doc = self.doc
        doc.core_properties.title = "面向非专业用户的实时可编辑演示文稿生成系统——毕业设计（论文）开题报告"
        doc.core_properties.author = ""
        doc.core_properties.last_modified_by = ""
        doc.core_properties.comments = ""

        normal = doc.styles["Normal"]
        _set_style_font(normal, BODY_CN, BODY_EN, BODY_SIZE)
        pf = normal.paragraph_format
        pf.line_spacing = 1.5
        pf.space_before = Pt(0)
        pf.space_after = Pt(3)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        # 标题样式（同时保留大纲级别，供目录域收集）
        specs = {
            "Heading 1": (HEAD_CN, 16, False, 18, 10),
            "Heading 2": (HEAD_CN, 14, False, 12, 6),
            "Heading 3": (HEAD_CN, 12, False, 8, 4),
        }
        for name, (cn, size, bold, before, after) in specs.items():
            st = doc.styles[name]
            _set_style_font(st, cn, BODY_EN, size, bold=bold, color=RGBColor(0, 0, 0))
            st.paragraph_format.space_before = Pt(before)
            st.paragraph_format.space_after = Pt(after)
            st.paragraph_format.line_spacing = 1.3
            st.paragraph_format.keep_with_next = True
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        # 目录/正文中不显示标题的蓝色下划线等主题样式残留
        for name in ("Title", "Subtitle"):
            try:
                st = doc.styles[name]
                _set_style_font(st, HEAD_CN, BODY_EN, 24, bold=True, color=RGBColor(0, 0, 0))
            except KeyError:
                pass

    def _setup_section(self):
        sec = self.doc.sections[0]
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.54)
        sec.bottom_margin = Cm(2.54)
        sec.left_margin = Cm(3.0)
        sec.right_margin = Cm(2.6)
        sec.header_distance = Cm(1.5)
        sec.footer_distance = Cm(1.45)
        sec.different_first_page_header_footer = self.different_first_page

    def _setup_header_footer(self):
        sec = self.doc.sections[0]
        # 页眉
        p = sec.header.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(self.header_text)
        _set_run_font(run, BODY_CN, BODY_EN, 9, color=GRAY)
        _para_border(p, color="BFCEDD", sz=6, edge="bottom")

        # 页脚：— PAGE —
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fp.paragraph_format.space_before = Pt(0)
        r1 = fp.add_run("— ")
        _set_run_font(r1, BODY_CN, BODY_EN, 9, color=GRAY)
        self._add_field(fp, "PAGE")
        r2 = fp.add_run(" —")
        _set_run_font(r2, BODY_CN, BODY_EN, 9, color=GRAY)

        # 首页（封面）不显示页眉页脚
        if self.different_first_page:
            for part in (sec.first_page_header, sec.first_page_footer):
                part.is_linked_to_previous = False
                if part.paragraphs:
                    part.paragraphs[0].text = ""

    def _add_field(self, paragraph, instr, placeholder="1"):
        run = paragraph.add_run()
        _set_run_font(run, BODY_CN, BODY_EN, 9, color=GRAY)
        begin = OxmlElement("w:fldChar")
        begin.set(qn("w:fldCharType"), "begin")
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = f" {instr} "
        sep = OxmlElement("w:fldChar")
        sep.set(qn("w:fldCharType"), "separate")
        t = OxmlElement("w:t")
        t.text = placeholder
        end = OxmlElement("w:fldChar")
        end.set(qn("w:fldCharType"), "end")
        for el in (begin, it, sep, t, end):
            run._r.append(el)

    # ---------- 行内富文本 ----------
    def _add_rich(self, paragraph, text, size=BODY_SIZE, bold=False,
                  cn=BODY_CN, en=BODY_EN, color=None):
        for part in INLINE_RE.split(text):
            if not part:
                continue
            if part.startswith("**") and part.endswith("**") and len(part) > 4:
                run = paragraph.add_run(part[2:-2])
                _set_run_font(run, cn, en, size, bold=True, color=color)
            elif part.startswith("`") and part.endswith("`") and len(part) > 2:
                run = paragraph.add_run(part[1:-1])
                _set_run_font(run, cn, CODE_FONT, size - 1, bold=bold, color=color)
            elif re.fullmatch(r"\[\d+(?:\s*[-,，]\s*\d+)*\]", part):
                run = paragraph.add_run(part)
                _set_run_font(run, cn, en, size, bold=bold, color=color)
                run.font.superscript = True
            else:
                run = paragraph.add_run(part)
                _set_run_font(run, cn, en, size, bold=bold, color=color)

    # ---------- 块级元素 ----------
    def add_paragraph(self, text):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent = Pt(BODY_SIZE * 2)
        pf.line_spacing = 1.5
        pf.space_before = Pt(0)
        pf.space_after = Pt(3)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        self._add_rich(p, text)
        return p

    def add_doctitle(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        _set_run_font(run, HEAD_CN, BODY_EN, 20, bold=True,
                      color=RGBColor(0, 0, 0))

    def add_subtitle(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        _set_run_font(run, KAI_CN, BODY_EN, 12.5, color=GRAY)

    def add_meta(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(12)
        run = p.add_run(text)
        _set_run_font(run, BODY_CN, BODY_EN, 9.5, color=GRAY)
        _para_border(p, color="1F4E79", sz=8, edge="bottom")

    def add_heading(self, text, level):
        p = self.doc.add_heading(level=level)
        p.paragraph_format.page_break_before = False
        self._add_rich(p, text, size={1: 16, 2: 14, 3: 12}[level], cn=HEAD_CN,
                       bold=False, color=RGBColor(0, 0, 0))
        return p

    def add_bullet(self, text, level=0):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.74 + 0.62 * level)
        pf.first_line_indent = Cm(-0.37)
        pf.line_spacing = 1.5
        pf.space_before = Pt(0)
        pf.space_after = Pt(2)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        mark = "• " if level == 0 else "– "
        run = p.add_run(mark)
        _set_run_font(run, BODY_CN, BODY_EN, BODY_SIZE)
        self._add_rich(p, text)
        return p

    def add_note(self, text):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.5)
        pf.right_indent = Cm(0.5)
        pf.line_spacing = 1.35
        pf.space_before = Pt(6)
        pf.space_after = Pt(8)
        _shade(p._p.get_or_add_pPr(), "F2F6FA")
        _para_border(p, color="2E86AB", sz=18, edge="left")
        self._add_rich(p, text, size=10.5, color=DARK)
        return p

    def add_caption(self, text, kind="table"):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent = Pt(0)
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before = Pt(10 if kind == "table" else 6)
        pf.space_after = Pt(4 if kind == "table" else 10)
        pf.line_spacing = 1.2
        pf.keep_with_next = kind == "table"
        self._add_rich(p, text, size=CAPTION_SIZE, bold=True)
        return p

    def add_figure(self, path, caption, width_cm=15.0):
        if not os.path.isabs(path):
            path = os.path.join(self.base_dir, path)
        if not os.path.exists(path):
            raise FileNotFoundError(f"图片不存在：{path}")
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent = Pt(0)
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before = Pt(10)
        pf.space_after = Pt(4)
        pf.keep_with_next = True
        run = p.add_run()
        run.add_picture(path, width=Cm(width_cm))
        self.add_caption(caption, kind="figure")

    def add_table(self, header, rows, widths=None, caption=None, align=None):
        ncol = len(header)
        if widths is None:
            if ncol == 2:
                widths = [4.4, CONTENT_W - 4.4]
            elif ncol == 3:
                widths = [3.0, 6.4, CONTENT_W - 9.4]
            elif ncol == 4:
                widths = [3.0, 4.0, 4.0, CONTENT_W - 11.0]
            else:
                widths = [CONTENT_W / ncol] * ncol
        if abs(sum(widths) - CONTENT_W) > 0.05:
            scale = CONTENT_W / sum(widths)
            widths = [w * scale for w in widths]

        table = self.doc.add_table(rows=1, cols=ncol)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        table.allow_autofit = False
        _table_borders(table)
        _table_width(table, widths)

        # 表头
        hdr = table.rows[0]
        _repeat_header(hdr)
        _cant_split(hdr)
        hdr.height = Cm(0.72)
        for j, text in enumerate(header):
            cell = hdr.cells[j]
            cell.width = Cm(widths[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _shade(cell._tc.get_or_add_tcPr(), "1F4E79")
            _set_cell_margins(cell, top=50, bottom=50)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            self._add_rich(p, text, size=TABLE_SIZE, bold=True, color=WHITE)

        # 数据行
        for i, row in enumerate(rows):
            tr = table.add_row()
            _cant_split(tr)
            for j, text in enumerate(row):
                cell = tr.cells[j]
                cell.width = Cm(widths[j])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                _set_cell_margins(cell)
                if i % 2 == 1:
                    _shade(cell._tc.get_or_add_tcPr(), "F6F9FC")
                p = cell.paragraphs[0]
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.15
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (
                    align and j < len(align) and align[j] == "c"
                ) else WD_ALIGN_PARAGRAPH.LEFT
                self._add_rich(p, str(text), size=TABLE_SIZE)

        if len(rows) <= 4:
            _keep_table_together(table)

        # 表后留白
        tail = self.doc.add_paragraph()
        tail.paragraph_format.space_before = Pt(0)
        tail.paragraph_format.space_after = Pt(4)
        tail.paragraph_format.line_spacing = 0.6
        return table

    def add_code(self, code_lines):
        for line in code_lines:
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.first_line_indent = Pt(0)
            pf.left_indent = Cm(0.35)
            pf.right_indent = Cm(0.35)
            pf.line_spacing = 1.0
            pf.space_before = Pt(2 if line == code_lines[0] else 0)
            pf.space_after = Pt(2 if line == code_lines[-1] else 0)
            _shade(p._p.get_or_add_pPr(), "F5F7FA")
            run = p.add_run(line if line else " ")
            _set_run_font(run, BODY_CN, CODE_FONT, 8.5, color=RGBColor(0x24, 0x2B, 0x33))

    def add_equation(self, text):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.first_line_indent = Pt(0)
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before = Pt(6)
        pf.space_after = Pt(6)
        for part in re.split(r"(_\{[^}]*\}|\^\{[^}]*\})", text):
            if not part:
                continue
            if part.startswith("_{") and part.endswith("}"):
                run = p.add_run(part[2:-1])
                _set_run_font(run, BODY_CN, "Cambria Math", 11.5)
                run.font.subscript = True
            elif part.startswith("^{") and part.endswith("}"):
                run = p.add_run(part[2:-1])
                _set_run_font(run, BODY_CN, "Cambria Math", 11.5)
                run.font.superscript = True
            else:
                run = p.add_run(part)
                _set_run_font(run, BODY_CN, "Cambria Math", 11.5, italic=False)

    def add_reference(self, text):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.74)
        pf.first_line_indent = Cm(-0.74)
        pf.line_spacing = 1.3
        pf.space_before = Pt(0)
        pf.space_after = Pt(2)
        pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
        self._add_rich(p, text, size=10.5)

    # ---------- 特殊页 ----------
    def add_cover(self):
        doc = self.doc
        for _ in range(3):
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run("毕业设计（论文）开题报告")
        _set_run_font(run, HEAD_CN, BODY_EN, 18, bold=False, color=GRAY)
        _para_border(p, color="1F4E79", sz=12, edge="bottom")

        for _ in range(2):
            doc.add_paragraph()

        for line in ("面向非专业用户的实时可编辑", "演示文稿生成系统"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.15
            run = p.add_run(line)
            _set_run_font(run, HEAD_CN, BODY_EN, 25, bold=True, color=RGBColor(0, 0, 0))

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run("——基于结构化中间表示与多模态模板归纳的 MajorAgent 扩展")
        _set_run_font(run, KAI_CN, BODY_EN, 13, color=GRAY)

        for _ in range(2):
            doc.add_paragraph()

        # 信息栏：用带下划线的全角空格模拟填写线，避免表格边框在
        # LibreOffice/Word 之间渲染不一致。
        info = ["学    院", "专    业", "班    级", "学生姓名", "学    号", "指导教师"]
        for label in info:
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(2.8)
            pf.right_indent = Cm(0)
            pf.first_line_indent = Cm(0)
            pf.space_before = Pt(5)
            pf.space_after = Pt(5)
            pf.line_spacing = 1.0
            pf.tab_stops.add_tab_stop(Cm(5.0), WD_TAB_ALIGNMENT.RIGHT)
            r0 = p.add_run(label + "：")
            _set_run_font(r0, HEAD_CN, BODY_EN, 12)
            p.add_run("\t")
            r1 = p.add_run("　" * 18)
            _set_run_font(r1, BODY_CN, BODY_EN, 12)
            r1.font.underline = True

        for _ in range(4):
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(0)

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("2026 年 11 月")
        _set_run_font(run, BODY_CN, BODY_EN, 12, color=GRAY)

        self.page_break()

    def add_toc_head(self):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(12)
        run = p.add_run("目    录")
        _set_run_font(run, HEAD_CN, BODY_EN, 16, bold=False, color=RGBColor(0, 0, 0))

    def add_toc(self):
        if self.toc_entries:
            self._add_toc_static(self.toc_entries)
            return

        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        run = p.add_run()
        _set_run_font(run, BODY_CN, BODY_EN, 11)

        begin = OxmlElement("w:fldChar")
        begin.set(qn("w:fldCharType"), "begin")
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = r' TOC \o "1-2" \h \z \u '
        sep = OxmlElement("w:fldChar")
        sep.set(qn("w:fldCharType"), "separate")
        t = OxmlElement("w:t")
        t.text = "目录将在打开文档时自动更新；若未更新，请右键选择“更新域”。"
        end = OxmlElement("w:fldChar")
        end.set(qn("w:fldCharType"), "end")
        for el in (begin, it, sep, t, end):
            run._r.append(el)

    def _add_toc_static(self, entries):
        for e in entries:
            level = int(e.get("level", 1))
            title = str(e.get("title", "")).strip()
            page = str(e.get("page", "")).strip()
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.first_line_indent = Pt(0)
            pf.left_indent = Cm(0 if level == 1 else 0.74)
            pf.right_indent = Cm(0)
            pf.space_before = Pt(2 if level == 1 else 0)
            pf.space_after = Pt(0)
            pf.line_spacing = 0.95
            pf.tab_stops.add_tab_stop(Cm(15.2), WD_TAB_ALIGNMENT.RIGHT,
                                      WD_TAB_LEADER.DOTS)
            size = 9 if level == 1 else 8.5
            run = p.add_run(title)
            _set_run_font(run, HEAD_CN if level == 1 else BODY_CN, BODY_EN,
                          size, bold=(level == 1))
            run2 = p.add_run("\t" + page)
            _set_run_font(run2, BODY_CN, BODY_EN, size)

    def add_opinion_page(self):
        self.page_break()
        for title in ("指导教师意见", "开题答辩小组意见"):
            p = self.doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(title)
            _set_run_font(run, HEAD_CN, BODY_EN, 14, bold=False, color=RGBColor(0, 0, 0))

            table = self.doc.add_table(rows=1, cols=1)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            table.autofit = False
            table.allow_autofit = False
            _table_borders(table, color="5B6B7C", sz=6)
            _table_width(table, [CONTENT_W])
            row = table.rows[0]
            row.height = Cm(7.2)
            row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
            cell = row.cells[0]
            cell.width = Cm(CONTENT_W)
            pcell = cell.paragraphs[0]
            pcell.paragraph_format.space_before = Pt(4)
            r = pcell.add_run(" ")
            _set_run_font(r, BODY_CN, BODY_EN, 10.5)

            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(18)
            run = p.add_run("签名：____________    日期：______ 年 ____ 月 ____ 日")
            _set_run_font(run, BODY_CN, BODY_EN, 10.5)

    def page_break(self):
        from docx.enum.text import WD_BREAK
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.add_run().add_break(WD_BREAK.PAGE)

    # ---------- 主循环 ----------
    def build(self):
        with open(self.md_path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()

        i = 0
        n = len(lines)
        while i < n:
            raw = lines[i]
            line = raw.rstrip()
            stripped = line.strip()

            if not stripped:
                i += 1
                continue

            if stripped == "{{COVER}}":
                self.add_cover()
                i += 1
                continue
            if stripped == "{{PAGEBREAK}}":
                self.page_break()
                i += 1
                continue
            if stripped == "{{TOCHEAD}}":
                self.add_toc_head()
                i += 1
                continue
            if stripped == "{{TOC}}":
                self.add_toc()
                i += 1
                continue
            if stripped.startswith("{{DOCTITLE:"):
                self.add_doctitle(stripped[11:-2] if stripped.endswith("}}") else stripped[11:])
                i += 1
                continue
            if stripped.startswith("{{SUBTITLE:"):
                self.add_subtitle(stripped[11:-2] if stripped.endswith("}}") else stripped[11:])
                i += 1
                continue
            if stripped.startswith("{{META:"):
                self.add_meta(stripped[7:-2] if stripped.endswith("}}") else stripped[7:])
                i += 1
                continue
            if stripped == "{{OPINION}}":
                self.add_opinion_page()
                i += 1
                continue

            if stripped.startswith("{{FIG:"):
                body = stripped[6:-2] if stripped.endswith("}}") else stripped[6:]
                parts = [x.strip() for x in body.split("|")]
                path = parts[0]
                caption = parts[1] if len(parts) > 1 else ""
                width = float(parts[2]) if len(parts) > 2 else 15.0
                self.add_figure(path, caption, width)
                i += 1
                continue

            if stripped.startswith("{{TCAP:"):
                caption = stripped[7:-2] if stripped.endswith("}}") else stripped[7:]
                self.add_caption(caption, kind="table")
                i += 1
                continue

            if stripped.startswith("{{TW:"):
                body = stripped[5:-2] if stripped.endswith("}}") else stripped[5:]
                self._pending_widths = [float(x) for x in body.split(",")]
                i += 1
                continue

            if stripped.startswith("{{EQ:"):
                body = stripped[5:-2] if stripped.endswith("}}") else stripped[5:]
                self.add_equation(body)
                i += 1
                continue

            if stripped.startswith("```"):
                i += 1
                code = []
                while i < n and not lines[i].strip().startswith("```"):
                    code.append(lines[i])
                    i += 1
                i += 1
                self.add_code(code if code else [""])
                continue

            if stripped.startswith("|"):
                table_lines = []
                while i < n and lines[i].strip().startswith("|"):
                    table_lines.append(lines[i].strip())
                    i += 1
                self._emit_table(table_lines)
                continue

            if stripped.startswith("# "):
                self.add_heading(stripped[2:].strip(), 1)
                i += 1
                continue
            if stripped.startswith("## "):
                self.add_heading(stripped[3:].strip(), 2)
                i += 1
                continue
            if stripped.startswith("### "):
                self.add_heading(stripped[4:].strip(), 3)
                i += 1
                continue

            if stripped.startswith("- "):
                self.add_bullet(stripped[2:].strip())
                i += 1
                continue

            if stripped.startswith("> "):
                self.add_note(stripped[2:].strip())
                i += 1
                continue

            if REF_RE.match(stripped):
                self.add_reference(stripped)
                i += 1
                continue

            self.add_paragraph(stripped)
            i += 1

        self.doc.save(self.out_path)
        return self.out_path

    def _emit_table(self, table_lines):
        rows = []
        for line in table_lines:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append(cells)
        if len(rows) < 2:
            return
        # 第二行是分隔行
        sep = rows[1]
        if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in sep if c):
            header = rows[0]
            body = rows[2:]
            aligns = []
            for c in sep:
                c = c.replace(" ", "")
                if c.startswith(":") and c.endswith(":"):
                    aligns.append("c")
                elif c.startswith(":"):
                    aligns.append("l")
                elif c.endswith(":"):
                    aligns.append("r")
                else:
                    aligns.append("l")
        else:
            header = rows[0]
            body = rows[1:]
            aligns = ["l"] * len(header)

        ncol = len(header)
        body = [r + [""] * (ncol - len(r)) for r in body]
        body = [r[:ncol] for r in body]
        widths = self._pending_widths
        self._pending_widths = None
        self.add_table(header, body, widths=widths, align=aligns)


def main():
    if len(sys.argv) < 3:
        print("用法: python md2docx.py input.md output.docx")
        sys.exit(1)
    md = sys.argv[1]
    out = sys.argv[2]
    builder = ProposalBuilder(md, out)
    builder.build()
    print(f"saved: {out}")


if __name__ == "__main__":
    main()
