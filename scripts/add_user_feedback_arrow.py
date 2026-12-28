# -*- coding: utf-8 -*-
"""Add a feedback arrow from 用户编辑 back to 用户确认 on the path slide."""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "MajorAgent_项目简介.pptx"
OUT = ROOT / "scripts" / "_deck_arrow.pptx"
EMU = 914400

prs = Presentation(SRC)
slide = next(
    slide for slide in prs.slides
    if any(
        shape.has_text_frame and shape.text_frame.text.strip() == "用户确认"
        for shape in slide.shapes
    )
    and any(
        shape.has_text_frame and shape.text_frame.text.strip() == "用户编辑"
        for shape in slide.shapes
    )
)


def find_box(text):
    for shape in slide.shapes:
        if shape.has_text_frame and shape.text_frame.text.strip() == text:
            return shape
    raise RuntimeError(f"box not found: {text}")


confirm = find_box("用户确认")
edit = find_box("用户编辑")
confirm_cx = (confirm.left + confirm.width / 2) / EMU
edit_cx = (edit.left + edit.width / 2) / EMU
box_top = min(confirm.top, edit.top) / EMU
route_y = box_top - 0.39


def add_segment(x1, y1, x2, y2, arrow=False):
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    try:
        conn.shadow.inherit = False
    except Exception:
        pass
    conn.line.color.rgb = RGBColor.from_string("A9BCD0")
    conn.line.width = Pt(1.25)
    ln = conn.line._get_or_add_ln()
    ln.set("cap", "rnd")
    for tag in ("a:headEnd", "a:tailEnd"):
        for el in ln.findall(qn(tag)):
            ln.remove(el)
    if arrow:
        tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
        ln.append(tail)
    return conn


# U-shaped path above the project path row:
# 用户编辑(top) -> up -> left -> down into 用户确认(top)
add_segment(edit_cx, box_top, edit_cx, route_y)
add_segment(edit_cx, route_y, confirm_cx, route_y)
add_segment(confirm_cx, route_y, confirm_cx, box_top, arrow=True)

prs.save(OUT)
check = Presentation(OUT)
print("saved", OUT)
print("slides", len(check.slides))
print("route", (confirm_cx, edit_cx, box_top, route_y))
