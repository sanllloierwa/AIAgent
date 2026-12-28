# -*- coding: utf-8 -*-
"""Replace the Paper2Poster row in the tech-route table with this project's row."""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "创新实践III_汇报.pptx"
OUT = ROOT / "scripts" / "_deck_project_row.pptx"

prs = Presentation(SRC)


def set_cell_text(cell, text):
    tf = cell.text_frame
    if len(tf.paragraphs) != 1:
        raise RuntimeError(f"expected one paragraph in cell, got {len(tf.paragraphs)}")
    p = tf.paragraphs[0]
    if not p.runs:
        raise RuntimeError("cell has no run to preserve formatting from")
    first = p.runs[0]
    for extra in p.runs[1:]:
        extra._r.getparent().remove(extra._r)
    first.text = text


def replace_run_text(shape, text):
    tf = shape.text_frame
    p = tf.paragraphs[0]
    if not p.runs:
        shape.text_frame.text = text
        return
    first = p.runs[0]
    for extra in p.runs[1:]:
        extra._r.getparent().remove(extra._r)
    first.text = text


slide = next(
    slide for slide in prs.slides
    if any(
        shape.has_text_frame and shape.text_frame.text.strip() == "技术路线对比"
        for shape in slide.shapes
    )
)
table_shape = next(shape for shape in slide.shapes if shape.has_table)
table = table_shape.table
row_index = next(
    i for i, row in enumerate(table.rows)
    if any("Paper2Poster" in cell.text for cell in row.cells)
)

new_values = [
    "本项目的技术路线",
    "MajorAgent（本项目）",
    "DeepSeek API / 离线；Python 标准库 HTTP + SSE；原生 JS；JSON Deck；"
    "Reveal.js HTML / PPTX 导出",
    "可运行原型；生成—编辑—导出闭环；HTML / PPTX 双导出；未做统一基准评测",
]
for ci, value in enumerate(new_values):
    set_cell_text(table.cell(row_index, ci), value)

for shape in slide.shapes:
    if shape.has_text_frame and shape.text_frame.text.startswith("资料："):
        replace_run_text(
            shape,
            "资料：其他项目来自论文 / README；本项目为当前可运行原型；"
            "任务与指标不同，不宜直接横比。",
        )

if slide.has_notes_slide:
    slide.notes_slide.notes_text_frame.text = (
        "表中前四行其他工作的技术路线与结果来自公开资料："
        "MultiAgentPPT（A2A + MCP + ADK，多智能体并行）；"
        "PPTAgent / DeepPresenter（Docker 沙箱、渲染反馈、html2pptx）；"
        "AutoPresent（CVPR 2025，SlidesBench）与 SlideCoder（EMNLP 2025，最多领先 40.5 分）；"
        "LandPPT 与 Presentation AI（全栈平台）。"
        "最后一行为本项目：Python 标准库 HTTP + SSE、原生 JS、JSON Deck、"
        "DeepSeek API / 离线、Reveal.js HTML 与 PPTX 导出；当前是可运行原型，未做统一基准评测。"
        "性能指标口径不同，不能直接横比。"
    )

prs.save(OUT)
check = Presentation(OUT)
table_check = next(
    shape.table for shape in list(check.slides)[4].shapes if shape.has_table
)
print("saved", OUT)
print("slides", len(check.slides))
print("last row:", [cell.text for cell in list(table_check.rows)[-1].cells])
print("notes:", list(check.slides)[4].notes_slide.notes_text_frame.text)
