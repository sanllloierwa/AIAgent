# -*- coding: utf-8 -*-
"""Remove slide 3 (traditional manual workflow) from the project deck.

The working deck has already been consolidated by the user into
MajorAgent_项目简介.pptx.  This script updates that deck in place after a
backup has been made by the caller, and updates the table of contents,
speaker notes and page numbers accordingly.
"""
from __future__ import annotations

from pathlib import Path
import re

from pptx import Presentation
from pptx.util import Inches

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "MajorAgent_项目简介.pptx"
OUT = ROOT / "scripts" / "_deck_12pages.pptx"

prs = Presentation(SRC)

# --- delete slide 3 ---------------------------------------------------------
slide_id_list = prs.slides._sldIdLst
slide_ids = list(slide_id_list)
if len(slide_ids) != 13:
    raise RuntimeError(f"expected 13 slides, found {len(slide_ids)}")
target = slide_ids[2]
rid = target.rId
prs.part.drop_rel(rid)
slide_id_list.remove(target)


def set_paragraph_text(p, text):
    runs = list(p.runs)
    if not runs:
        return False
    runs[0].text = text
    for run in runs[1:]:
        run.text = ""
    return True


# --- update the table of contents description and its speaker notes --------
toc_slide = prs.slides[1]
old_desc = "传统人工流程 · 市场 Agent 路径对比"
new_desc = "PPT Agent 路径对比"
for shape in toc_slide.shapes:
    if not shape.has_text_frame:
        continue
    for p in shape.text_frame.paragraphs:
        if old_desc in p.text:
            set_paragraph_text(p, p.text.replace(old_desc, new_desc))
if toc_slide.has_notes_slide:
    notes = toc_slide.notes_slide.notes_text_frame.text
    toc_slide.notes_slide.notes_text_frame.text = notes.replace(
        "项目背景部分用图画对比传统人工流程、市场 Agent 路径和本项目路径",
        "项目背景部分用图画对比市场 Agent 路径和本项目路径",
    )

# --- renumber remaining slides to xx / 12 ----------------------------------
for idx, slide in enumerate(prs.slides, 1):
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        if shape.top < Inches(6.8):
            continue
        for p in shape.text_frame.paragraphs:
            if re.fullmatch(r"\d{2}\s*/\s*\d{2}", p.text.strip()):
                set_paragraph_text(p, f"{idx:02d} / 12")

prs.save(OUT)

# --- verification -----------------------------------------------------------
check = Presentation(OUT)
remaining_text = []
for i, slide in enumerate(check.slides, 1):
    for shape in slide.shapes:
        if shape.has_text_frame and shape.text_frame.text.strip():
            text = shape.text_frame.text
            if "传统人工" in text or "人与软件" in text:
                remaining_text.append((i, text))
    if slide.has_notes_slide:
        notes = slide.notes_slide.notes_text_frame.text
        if "传统人工" in notes or "人与软件" in notes:
            remaining_text.append((i, "NOTES: " + notes))
print("slides:", len(check.slides))
print("slides with pictures:", [
    i for i, slide in enumerate(check.slides, 1)
    if any(sh.shape_type == 13 for sh in slide.shapes)
])
print("remaining removed-topic references:", remaining_text)
print("page numbers:", [
    sh.text_frame.text for slide in check.slides for sh in slide.shapes
    if sh.has_text_frame and re.fullmatch(r"\d{2}\s*/\s*\d{2}", sh.text_frame.text.strip())
])
print("toc descriptions:", [
    sh.text_frame.text for sh in list(check.slides)[1].shapes
    if sh.has_text_frame and "路径对比" in sh.text_frame.text and "项目背景" not in sh.text_frame.text
])
