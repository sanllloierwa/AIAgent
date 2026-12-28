# -*- coding: utf-8 -*-
"""Make the arrow between 逐页生成 and 编辑 bidirectional on slide 4."""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.shapes.connector import Connector
from pptx.util import Inches

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "创新实践III_汇报.pptx"
OUT = ROOT / "scripts" / "_deck_bidir_arrow.pptx"

prs = Presentation(SRC)
slide = next(
    slide for slide in prs.slides
    if any(
        shape.has_text_frame and shape.text_frame.text.strip() == "一条主线：Slide IR 与用户流程"
        for shape in slide.shapes
    )
)


def find_step(prefix):
    for shape in slide.shapes:
        if shape.has_text_frame and shape.text_frame.text.strip().startswith(prefix):
            return shape
    raise RuntimeError(f"step not found: {prefix}")


step_page = find_step("③ 逐页生成")
step_edit = find_step("④ 编辑")
connectors = [shape for shape in slide.shapes if isinstance(shape, Connector)]
between = [
    shape for shape in connectors
    if shape.left >= step_page.left
    and shape.left <= step_page.left + step_page.width
    and shape.top >= step_page.top + step_page.height - Inches(0.03)
    and shape.top + shape.height <= step_edit.top + Inches(0.03)
]
if len(between) != 1:
    raise RuntimeError(f"expected one connector between steps, found {len(between)}")
connector = between[0]

ln = connector.line._get_or_add_ln()
for tag in ("a:headEnd", "a:tailEnd"):
    for el in ln.findall(qn(tag)):
        ln.remove(el)
head = ln.makeelement(qn("a:headEnd"), {"type": "triangle", "w": "med", "len": "med"})
tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
ln.append(head)
ln.append(tail)

prs.save(OUT)
check = Presentation(OUT)
check_slide = list(check.slides)[3]
check_connector = next(
    shape for shape in check_slide.shapes
    if isinstance(shape, Connector) and shape.name == connector.name
)
check_ln = check_connector.line._get_or_add_ln()
print("saved", OUT)
print("connector", connector.name, connector.left / 914400, connector.top / 914400)
print("head", check_ln.find(qn("a:headEnd")).get("type"))
print("tail", check_ln.find(qn("a:tailEnd")).get("type"))
