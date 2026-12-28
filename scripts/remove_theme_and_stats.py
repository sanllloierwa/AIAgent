# -*- coding: utf-8 -*-
"""Remove the theme slide and the generation-stats block, then rebalance the page.

Outputs an intermediate deck for visual verification.  After verification the
caller copies it over MajorAgent_项目简介.pptx.
"""
from __future__ import annotations

from pathlib import Path
import re

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Inches

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "MajorAgent_项目简介.pptx"
OUT = ROOT / "scripts" / "_deck_11pages.pptx"

prs = Presentation(SRC)


def slide_has_text(slide, text):
    return any(
        shape.has_text_frame and shape.text_frame.text.strip() == text
        for shape in slide.shapes
    )


def slide_title(slide):
    for shape in slide.shapes:
        if shape.has_text_frame and shape.text_frame.text.strip():
            return shape.text_frame.text.strip()
    return ""


def set_paragraph_text(p, text):
    runs = list(p.runs)
    if not runs:
        return
    runs[0].text = text
    for run in runs[1:]:
        run.text = ""


# --- delete the theme/template slide ---------------------------------------
slide_ids = prs.slides._sldIdLst
target_index = next(
    (i for i, slide in enumerate(prs.slides) if slide_has_text(slide, "主题与样板")),
    None,
)
if target_index is None:
    raise RuntimeError("theme slide not found")
target = list(slide_ids)[target_index]
rid = target.rId
prs.part.drop_rel(rid)
slide_ids.remove(target)

# --- remove the dark "current implementation" stats block ------------------
gen_slide = next(
    (slide for slide in prs.slides if slide_has_text(slide, "分级生成")),
    None,
)
if gen_slide is None:
    raise RuntimeError("generation slide not found")
removed = []
for shape in list(gen_slide.shapes):
    # The stats block sits under the stage cards on the right side.
    if (shape.left >= Inches(7.0) and shape.top >= Inches(4.2)
            and shape.top + shape.height <= Inches(6.7)):
        removed.append(shape.name)
        shape._element.getparent().remove(shape._element)
print("removed stats shapes:", removed)

# --- center the remaining "生成入口" panel under the stage cards ------------
# The old left panel was 6.35 in wide at x=0.62.  Center that panel in the
# 12.09 in content area by shifting it +2.87 in.
for shape in gen_slide.shapes:
    if (shape.top >= Inches(4.2) and shape.top + shape.height <= Inches(6.7)
            and shape.left < Inches(7.0)):
        shape.left = shape.left + Inches(2.87)

# --- table of contents: the theme slide is gone -----------------------------
toc = prs.slides[1]
for shape in toc.shapes:
    if not shape.has_text_frame:
        continue
    for p in shape.text_frame.paragraphs:
        if p.text.strip() == "分级生成 · 三通道编辑 · 主题样板":
            set_paragraph_text(p, "分级生成 · 三通道编辑")

# --- renumber to xx / 11 ----------------------------------------------------
for idx, slide in enumerate(prs.slides, 1):
    for shape in slide.shapes:
        if not shape.has_text_frame or shape.top < Inches(6.8):
            continue
        for p in shape.text_frame.paragraphs:
            if re.fullmatch(r"\d{2}\s*/\s*\d{2}", p.text.strip()):
                set_paragraph_text(p, f"{idx:02d} / 11")

prs.save(OUT)

check = Presentation(OUT)
print("slides:", len(check.slides))
print("titles:", [slide_title(s) for s in check.slides])
print("page numbers:", [
    p.text for s in check.slides for sh in s.shapes if sh.has_text_frame
    for p in sh.text_frame.paragraphs
    if re.fullmatch(r"\d{2}\s*/\s*\d{2}", p.text.strip())
])
