# -*- coding: utf-8 -*-
"""Deck model, framework/slide generation, layout conversion and NL editing."""
from __future__ import annotations

import copy
import json
import os
import re
import uuid
from datetime import datetime

from deck_llm import chat_json, has_api_key

LAYOUTS = [
    "bullets", "two_col", "timeline", "stats", "cards",
    "flow", "quote", "table", "image_text",
]

THEMES = {
    "white": {
        "name": "简约白", "bg": "#ffffff", "fg": "#1b2a3a",
        "primary": "#1f4e79", "accent": "#e67e22", "muted": "#6b7a8c",
        "font": "Microsoft YaHei, PingFang SC, sans-serif",
        "description": "干净、通用，适合课程汇报与答辩",
    },
    "night": {
        "name": "深色科技", "bg": "#0f172a", "fg": "#e5edf7",
        "primary": "#38bdf8", "accent": "#f59e0b", "muted": "#94a3b8",
        "font": "Microsoft YaHei, PingFang SC, sans-serif",
        "description": "深色底、亮蓝强调，适合作品展示与技术分享",
    },
    "sky": {
        "name": "清爽蓝", "bg": "#f7fbff", "fg": "#17324d",
        "primary": "#2e86ab", "accent": "#e67e22", "muted": "#5b6b7c",
        "font": "Microsoft YaHei, PingFang SC, sans-serif",
        "description": "轻量商务，适合项目汇报与方案评审",
    },
    "beige": {
        "name": "学术米", "bg": "#fbf7ef", "fg": "#2b2b2b",
        "primary": "#8a5a2b", "accent": "#c0392b", "muted": "#6b6257",
        "font": "Microsoft YaHei, PingFang SC, sans-serif",
        "description": "温和、偏学术，适合论文答辩与人文主题",
    },
    "serif": {
        "name": "衬线学术", "bg": "#ffffff", "fg": "#222222",
        "primary": "#1f3a5f", "accent": "#a23b2a", "muted": "#666666",
        "font": "Georgia, 'Times New Roman', 'Songti SC', serif",
        "description": "衬线字体，正式、克制，适合研究报告",
    },
    "forest": {
        "name": "森林绿", "bg": "#f4faf6", "fg": "#14352a",
        "primary": "#1c7c54", "accent": "#d98e04", "muted": "#5b6b62",
        "font": "Microsoft YaHei, PingFang SC, sans-serif",
        "description": "自然、可持续主题，适合环保与教育内容",
    },
}


def is_mock() -> bool:
    return os.getenv("DECK_MOCK", "0").lower() in ("1", "true", "yes", "on")


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def _text(value, limit=120) -> str:
    if value is None:
        return ""
    value = str(value).strip()
    return value[:limit]


def _list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return [value]
    return [value]


def _str_list(value, limit=6, item_limit=90):
    out = []
    for item in _list(value):
        if isinstance(item, dict):
            item = item.get("text") or item.get("label") or item.get("value") or ""
        text = _text(item, item_limit)
        if text:
            out.append(text)
        if len(out) >= limit:
            break
    return out


def empty_content(layout: str) -> dict:
    if layout == "bullets":
        return {"bullets": []}
    if layout == "two_col":
        return {"left_head": "传统做法", "left": [], "right_head": "改进做法", "right": []}
    if layout == "timeline":
        return {"items": [{"year": "", "text": ""}]}
    if layout == "stats":
        return {"stats": [{"num": "", "label": ""}]}
    if layout == "cards":
        return {"cards": [{"head": "", "text": ""}]}
    if layout == "flow":
        return {"steps": []}
    if layout == "quote":
        return {"quote": "", "source": ""}
    if layout == "table":
        return {"headers": ["维度", "说明"], "rows": []}
    if layout == "image_text":
        return {"bullets": [], "image_query": ""}
    return {"bullets": []}


def normalize_content(layout: str, content) -> dict:
    """Coerce model output into the exact shape each layout expects."""
    if not isinstance(content, dict):
        content = {}
    if layout == "bullets":
        return {"bullets": _str_list(
            content.get("bullets") or content.get("points") or content.get("items"), 6)}
    if layout == "two_col":
        return {
            "left_head": _text(content.get("left_head") or content.get("leftTitle") or "传统做法", 30),
            "left": _str_list(content.get("left") or content.get("left_items") or content.get("leftPoints"), 4),
            "right_head": _text(content.get("right_head") or content.get("rightTitle") or "改进做法", 30),
            "right": _str_list(content.get("right") or content.get("right_items") or content.get("rightPoints"), 4),
        }
    if layout == "timeline":
        items = []
        for raw in _list(content.get("items") or content.get("timeline"))[:6]:
            if isinstance(raw, dict):
                items.append({"year": _text(raw.get("year") or raw.get("time"), 20),
                              "text": _text(raw.get("text") or raw.get("label"), 100)})
            else:
                items.append({"year": "", "text": _text(raw, 100)})
        return {"items": items}
    if layout == "stats":
        stats = []
        for raw in _list(content.get("stats") or content.get("items"))[:4]:
            if isinstance(raw, dict):
                stats.append({"num": _text(raw.get("num") or raw.get("value"), 20),
                              "label": _text(raw.get("label") or raw.get("text"), 60)})
            else:
                stats.append({"num": _text(raw, 20), "label": ""})
        return {"stats": stats}
    if layout == "cards":
        cards = []
        for raw in _list(content.get("cards") or content.get("items"))[:4]:
            if isinstance(raw, dict):
                cards.append({"head": _text(raw.get("head") or raw.get("title"), 30),
                              "text": _text(raw.get("text") or raw.get("body"), 120)})
            else:
                cards.append({"head": "", "text": _text(raw, 120)})
        return {"cards": cards}
    if layout == "flow":
        return {"steps": _str_list(content.get("steps") or content.get("items"), 6, 40)}
    if layout == "quote":
        return {"quote": _text(content.get("quote") or content.get("text"), 140),
                "source": _text(content.get("source") or content.get("from"), 50)}
    if layout == "table":
        headers = _str_list(content.get("headers"), 6, 30)
        rows = []
        for raw in _list(content.get("rows"))[:8]:
            cells = _str_list(raw, 6, 50)
            if cells:
                rows.append(cells)
        return {"headers": headers or ["维度", "说明"], "rows": rows}
    if layout == "image_text":
        return {"bullets": _str_list(
            content.get("bullets") or content.get("points") or content.get("items"), 5),
            "image_query": _text(content.get("image_query") or content.get("imageQuery"), 80)}
    return {"bullets": []}


def _topic_of(requirement: str) -> str:
    text = (requirement or "").strip()
    text = re.sub(r"^(帮我|请|我想|需要|能不能)?\s*(生成|做|制作|写|设计)?\s*(一份|一个|一页)?\s*(关于)?\s*", "", text)
    text = re.sub(r"^给.{0,12}?(讲|介绍|分享|汇报)", "", text)
    text = re.sub(r"[，,]\s*\d+\s*节.*$", "", text)
    text = re.sub(r"(的)?\s*(PPT|ppt|演示文稿|幻灯片|汇报|课件).*$", "", text).strip("，。,.!！?？ ")
    return text[:30] or "演示文稿"


def _mock_framework(requirement: str, n_sections: int) -> dict:
    topic = _topic_of(requirement)
    catalog = [
        ("背景与问题", ["为什么现在讨论这个话题", "现状与关键矛盾"]),
        ("核心概念", ["核心概念与边界", "关键要素拆解"]),
        ("方法与路径", ["整体思路与框架", "实施步骤与节奏"]),
        ("案例与数据", ["典型案例", "数据与效果"]),
        ("总结与展望", ["主要结论", "下一步行动"]),
        ("风险与应对", ["主要风险", "应对策略"]),
    ]
    n = max(3, min(6, int(n_sections or 5)))
    sections = []
    for i, (title, slides) in enumerate(catalog[:n], 1):
        sections.append({
            "title": title,
            "slides": [{"title": s, "layout": _guess_layout(s)} for s in slides],
        })
    return {
        "title": topic if len(topic) <= 24 else topic[:22] + "…",
        "subtitle": "从背景到行动的完整梳理",
        "sections": sections,
    }


def _guess_layout(title: str) -> str:
    t = title or ""
    if re.search(r"数据|效果|指标|规模", t):
        return "stats"
    if re.search(r"对比|矛盾|传统|改进|区别", t):
        return "two_col"
    if re.search(r"流程|步骤|路径|节奏|实施", t):
        return "flow"
    if re.search(r"案例|应用|实践", t):
        return "cards"
    if re.search(r"时间|历程|发展|阶段", t):
        return "timeline"
    return "bullets"


def _mock_slide(deck: dict, slide: dict) -> dict:
    section = _section_title(deck, slide.get("section_id"))
    title = slide.get("title") or "核心内容"
    layout = _guess_layout(title)
    if layout == "stats":
        content = {
            "stats": [
                {"num": "3×", "label": "内容产出效率"},
                {"num": "60%", "label": "重复排版时间下降"},
                {"num": "2 周", "label": "从框架到成稿"},
            ]
        }
    elif layout == "two_col":
        content = {
            "left_head": "传统做法",
            "left": ["依赖人工模板", "内容与样式耦合", "修改需要整体重来"],
            "right_head": "结构化做法",
            "right": ["内容与样式分离", "按页生成与编辑", "改一处不影响全局"],
        }
    elif layout == "flow":
        content = {"steps": ["明确问题", "生成框架", "填充内容", "校验导出"]}
    elif layout == "cards":
        content = {
            "cards": [
                {"head": "背景", "text": f"{section}中的真实问题与约束条件"},
                {"head": "做法", "text": "先用结构化框架拆解，再逐页展开"},
                {"head": "结果", "text": "内容更完整，修改成本更低"},
            ]
        }
    elif layout == "timeline":
        content = {
            "items": [
                {"year": "2023", "text": "完成原型与单轮生成"},
                {"year": "2024", "text": "引入检索增强与配图"},
                {"year": "2025", "text": "转向结构化表示与可编辑"},
            ]
        }
    elif layout == "quote":
        content = {"quote": "结构化表示是编辑能力的基础。", "source": "项目组"}
    elif layout == "table":
        content = {
            "headers": ["维度", "现状", "目标"],
            "rows": [
                ["生成方式", "整份批处理", "页级流式"],
                ["修改方式", "改源码/重生成", "直接操作"],
                ["产物", "HTML 源码", "IR + 多格式"],
            ],
        }
    elif layout == "image_text":
        content = {
            "bullets": [f"围绕「{title}」的核心判断", "配图用于说明结构，而不是装饰", "结论先行，再给证据"],
            "image_query": title,
        }
    else:
        content = {
            "bullets": [
                f"「{title}」是{section}部分需要先回答的问题，决定了后续内容的重心。",
                f"从实践看，{section}通常包含目标、路径与评估三个层面，三者需要同时成立。",
                "常见误区是把手段当成目标，导致内容很多但结论不清。",
                "因此，本页先给出判断，再用案例和数据展开。",
            ]
        }
    new = copy.deepcopy(slide)
    new.update({
        "title": title,
        "layout": layout,
        "content": normalize_content(layout, content),
        "notes": f"本页属于「{section}」，建议用 60—90 秒讲完。",
        "status": "ready",
        "updated_at": now(),
    })
    return new


def _section_title(deck: dict, section_id: str) -> str:
    for sec in deck.get("sections", []):
        if sec.get("id") == section_id:
            return sec.get("title", "")
    return ""


def _normalize_framework(raw, requirement: str, n_sections: int) -> dict:
    if not isinstance(raw, dict):
        return _mock_framework(requirement, n_sections)
    sections = raw.get("sections")
    if not isinstance(sections, list) or not sections:
        return _mock_framework(requirement, n_sections)
    clean = []
    for sec in sections[:8]:
        if not isinstance(sec, dict):
            continue
        title = _text(sec.get("title"), 40)
        if not title:
            continue
        slides = []
        for s in _list(sec.get("slides"))[:4]:
            if isinstance(s, dict):
                st = _text(s.get("title") or s.get("name"), 60)
                layout = s.get("layout") if s.get("layout") in LAYOUTS else "bullets"
            else:
                st = _text(s, 60)
                layout = "bullets"
            if st:
                slides.append({"title": st, "layout": layout})
        if not slides:
            slides = [{"title": title, "layout": "bullets"}]
        clean.append({"title": title, "slides": slides})
    if len(clean) < 2:
        return _mock_framework(requirement, n_sections)
    return {
        "title": _text(raw.get("title"), 60) or _topic_of(requirement),
        "subtitle": _text(raw.get("subtitle"), 80) or "从背景到行动的完整梳理",
        "sections": clean,
    }


def generate_framework(requirement: str, n_sections: int = 5):
    """Return (framework, mode). Uses LLM when available, mock otherwise."""
    if is_mock() or not has_api_key():
        return _mock_framework(requirement, n_sections), "offline"
    system = (
        "你是资深演示文稿策划专家。你只输出 JSON，不输出解释。"
        "你擅长把模糊需求拆成有逻辑递进的章节与页面标题。"
    )
    user = f"""用户需求：{requirement}

请先生成一份演示文稿的“大框架”，只到页面标题级，不要写正文内容。
要求：
1. 生成 4—6 个 section，每节 2—4 页。
2. 页面标题要具体，让人一眼知道这一页讲什么，避免“概述”“介绍”这类空标题。
3. 整体逻辑：背景/问题 → 核心概念 → 方法/路径 → 案例/数据 → 总结/行动。
4. layout 只能从 {', '.join(LAYOUTS)} 中选择；没有明显必要时统一用 bullets。
5. 只输出以下 JSON：
{{
  "title": "演示文稿总标题",
  "subtitle": "一句副标题",
  "sections": [
    {{"title": "章节名", "slides": [{{"title": "页面标题", "layout": "bullets"}}]}}
  ]
}}"""
    raw = chat_json(system, user, temperature=0.5, max_tokens=6000)
    if raw is None:
        return _mock_framework(requirement, n_sections), "offline"
    return _normalize_framework(raw, requirement, n_sections), "llm"


def create_deck(requirement: str, n_sections: int = 5, theme_id: str = "white") -> dict:
    theme_id = theme_id if theme_id in THEMES else "white"
    raw, mode = generate_framework(requirement, n_sections)
    sections = []
    slides = []
    for si, sec in enumerate(raw["sections"], 1):
        sec_id = f"sec-{si}"
        sections.append({"id": sec_id, "title": sec["title"]})
        for pi, slide in enumerate(sec["slides"], 1):
            layout = slide.get("layout") if slide.get("layout") in LAYOUTS else "bullets"
            slides.append({
                "id": f"sl-{si}-{pi}",
                "section_id": sec_id,
                "title": slide["title"],
                "layout": layout,
                "content": empty_content(layout),
                "notes": "",
                "status": "empty",
                "updated_at": now(),
            })
    return {
        "id": uid("deck"),
        "title": raw["title"],
        "subtitle": raw.get("subtitle", ""),
        "requirement": requirement,
        "theme": theme_id,
        "theme_name": THEMES[theme_id]["name"],
        "tokens": dict(THEMES[theme_id]),
        "mode": mode,
        "sections": sections,
        "slides": slides,
        "created_at": now(),
        "updated_at": now(),
    }


def generate_slide(deck: dict, slide: dict) -> dict:
    """Generate one slide's content. Returns {slide, mode}."""
    if is_mock() or not has_api_key():
        return {"slide": _mock_slide(deck, slide), "mode": "offline"}

    section = _section_title(deck, slide.get("section_id"))
    all_slides = deck.get("slides", [])
    idx = next((i for i, s in enumerate(all_slides) if s.get("id") == slide.get("id")), 0)
    prev_title = all_slides[idx - 1]["title"] if idx > 0 else "（无）"
    next_title = all_slides[idx + 1]["title"] if idx + 1 < len(all_slides) else "（无）"

    system = (
        "你是演示文稿内容专家。你只输出 JSON，不输出解释。"
        "内容要具体、可讲述，避免空话；一页只讲一个中心意思。"
    )
    user = f"""整份演示文稿标题：{deck.get('title')}
当前章节：{section}
当前页标题：{slide.get('title')}
上一页：{prev_title}
下一页：{next_title}

请只生成这一页的内容。要求：
1. 3—5 条要点，每条 15—45 字，必须是完整陈述句。
2. 不要重复其他页的内容；不要写“本页介绍”这类元话语。
3. layout 从 {', '.join(LAYOUTS)} 中选择；根据内容结构选择，而不是一律 bullets。
4. content 必须与 layout 匹配：
   bullets: {{"bullets": ["..."]}}
   two_col: {{"left_head": "...", "left": ["..."], "right_head": "...", "right": ["..."]}}
   timeline: {{"items": [{{"year": "2023", "text": "..."}}]}}
   stats: {{"stats": [{{"num": "60%", "label": "..."}}]}}
   cards: {{"cards": [{{"head": "...", "text": "..."}}]}}
   flow: {{"steps": ["..."]}}
   quote: {{"quote": "...", "source": "..."}}
   table: {{"headers": ["..."], "rows": [["..."]]}}
   image_text: {{"bullets": ["..."], "image_query": "英文配图关键词"}}
5. 只输出 JSON：{{"title": "页面标题", "layout": "bullets", "content": {{...}}, "notes": "演讲备注"}}"""
    raw = chat_json(system, user, temperature=0.5, max_tokens=4000)
    if not isinstance(raw, dict):
        return {"slide": _mock_slide(deck, slide), "mode": "offline"}

    layout = raw.get("layout") if raw.get("layout") in LAYOUTS else slide.get("layout", "bullets")
    content = normalize_content(layout, raw.get("content"))
    if not _content_has_text(layout, content):
        return {"slide": _mock_slide(deck, slide), "mode": "offline"}

    new = copy.deepcopy(slide)
    new.update({
        "title": _text(raw.get("title"), 60) or slide.get("title", ""),
        "layout": layout,
        "content": content,
        "notes": _text(raw.get("notes"), 300),
        "status": "ready",
        "updated_at": now(),
    })
    return {"slide": new, "mode": "llm"}


def slide_has_content(slide: dict) -> bool:
    return _content_has_text(slide.get("layout", "bullets"), slide.get("content") or {})


def _content_has_text(layout: str, content: dict) -> bool:
    if layout in ("bullets", "flow"):
        return bool(content.get("bullets") or content.get("steps"))
    if layout == "two_col":
        return bool(content.get("left") or content.get("right"))
    if layout in ("timeline", "stats", "cards"):
        return bool(content.get("items") or content.get("stats") or content.get("cards"))
    if layout == "quote":
        return bool(content.get("quote"))
    if layout == "table":
        return bool(content.get("rows"))
    if layout == "image_text":
        return bool(content.get("bullets") or content.get("image_query"))
    return False


def _rule_edit(slide: dict, instruction: str) -> dict:
    """Small offline fallback so the demo still works without an API."""
    new = copy.deepcopy(slide)
    msg = ""
    m = re.search(r"标题(?:改成|改为|换成|叫)\s*[“\"']?(.+?)[”\"']?$", instruction)
    if m:
        new["title"] = m.group(1).strip()[:60]
        msg = "已修改页面标题。"
    elif re.search(r"(加|添加|补充)(一|1)?条", instruction) and new.get("layout") == "bullets":
        new["content"].setdefault("bullets", []).append(
            re.sub(r"^.*?(加|添加|补充)(一|1)?条[：:，,]?", "", instruction).strip() or "补充一条要点"
        )
        msg = "已在要点列表中追加一条。"
    elif re.search(r"(删掉|删除)(最后|末尾)", instruction) and new.get("layout") == "bullets":
        if new["content"].get("bullets"):
            new["content"]["bullets"].pop()
            msg = "已删除最后一条要点。"
        else:
            msg = "当前页没有可删除的要点。"
    elif re.search(r"两栏|左右", instruction):
        new = convert_layout(new, "two_col")
        msg = "已切换为左右两栏版式。"
    elif re.search(r"时间线|历程", instruction):
        new = convert_layout(new, "timeline")
        msg = "已切换为时间线版式。"
    elif re.search(r"流程|步骤", instruction):
        new = convert_layout(new, "flow")
        msg = "已切换为流程版式。"
    elif re.search(r"数据|指标", instruction):
        new = convert_layout(new, "stats")
        msg = "已切换为数据指标版式。"
    else:
        msg = "离线模式只支持：改标题、加/删要点、切换两栏/时间线/流程/数据版式。"
        return {"slide": slide, "message": msg, "mode": "offline"}
    new["status"] = "ready"
    new["updated_at"] = now()
    return {"slide": new, "message": msg, "mode": "offline"}


def edit_slide_nl(deck: dict, slide: dict, instruction: str) -> dict:
    instruction = (instruction or "").strip()
    if not instruction:
        return {"slide": slide, "message": "请输入修改指令。", "mode": "offline"}

    # Global theme intents are handled here so the chat feels capable.
    if re.search(r"深色|暗色|夜间", instruction):
        return {"slide": slide, "message": "已切换为深色科技样板。",
                "theme": "night", "mode": "offline"}
    if re.search(r"浅色|简约|白色|干净", instruction):
        return {"slide": slide, "message": "已切换为简约白样板。",
                "theme": "white", "mode": "offline"}

    if is_mock() or not has_api_key():
        return _rule_edit(slide, instruction)

    section = _section_title(deck, slide.get("section_id"))
    system = (
        "你是演示文稿编辑助手。你只输出 JSON，不输出解释。"
        "你只修改用户指定的当前页，不新增页面，不改变页面 id。"
    )
    user = f"""整份标题：{deck.get('title')}
当前章节：{section}
当前页 JSON：
{json.dumps(slide, ensure_ascii=False, indent=1)}

用户修改指令：{instruction}

请返回修改后的当前页。要求：
1. 只改与指令相关的字段，其他内容尽量保持不变。
2. 除非用户明确要求换版式（如“改成两栏/时间线/流程”），否则保持当前 layout 不变。
3. layout 必须是 {', '.join(LAYOUTS)} 之一；content 必须与 layout 匹配。
4. 若指令涉及全局主题（如“深色”），不要改页面内容，把 theme 设为 night；否则 theme 省略。
5. 只输出 JSON：
{{"message": "一句话说明改了什么", "slide": {{...完整页面...}}}}"""
    raw = chat_json(system, user, temperature=0.3, max_tokens=4000)
    if not isinstance(raw, dict) or not isinstance(raw.get("slide"), dict):
        return _rule_edit(slide, instruction)

    new = copy.deepcopy(slide)
    incoming = raw["slide"]
    layout = incoming.get("layout") if incoming.get("layout") in LAYOUTS else new.get("layout", "bullets")
    new["layout"] = layout
    new["title"] = _text(incoming.get("title"), 60) or new.get("title", "")
    new["content"] = normalize_content(layout, incoming.get("content"))
    new["notes"] = _text(incoming.get("notes"), 300) or new.get("notes", "")
    new["status"] = "ready"
    new["updated_at"] = now()
    if not _content_has_text(layout, new["content"]):
        new["content"] = copy.deepcopy(slide.get("content", empty_content(layout)))
    return {"slide": new, "message": _text(raw.get("message"), 120) or "已按指令修改当前页。",
            "mode": "llm"}


def convert_layout(slide: dict, layout: str) -> dict:
    if layout not in LAYOUTS:
        return copy.deepcopy(slide)
    new = copy.deepcopy(slide)
    texts = _collect_texts(slide)
    content = _compose_layout(layout, texts, slide.get("title", ""))
    new["layout"] = layout
    new["content"] = content
    new["status"] = "ready" if texts else new.get("status", "empty")
    new["updated_at"] = now()
    return new


def _collect_texts(slide: dict) -> list[str]:
    c = slide.get("content") or {}
    out = []
    for key in ("bullets", "left", "right", "steps"):
        out.extend([str(x) for x in (c.get(key) or []) if str(x).strip()])
    for key in ("items", "stats", "cards"):
        for item in c.get(key) or []:
            if isinstance(item, dict):
                out.append(" ".join(str(item.get(k, "")) for k in ("year", "num", "head", "text", "label")).strip())
    if c.get("quote"):
        out.append(str(c["quote"]))
    for row in c.get("rows") or []:
        out.extend([str(x) for x in row])
    return [x for x in out if x.strip()]


def _compose_layout(layout: str, texts: list[str], title: str) -> dict:
    texts = texts or [f"围绕「{title}」展开说明"]
    if layout == "bullets":
        return {"bullets": texts[:6]}
    if layout == "two_col":
        mid = max(1, len(texts) // 2)
        return {"left_head": "现状", "left": texts[:mid][:4],
                "right_head": "改进", "right": texts[mid:][:4]}
    if layout == "timeline":
        return {"items": [{"year": f"阶段{i+1}", "text": t} for i, t in enumerate(texts[:5])]}
    if layout == "stats":
        return {"stats": [{"num": "—", "label": t} for t in texts[:4]]}
    if layout == "cards":
        return {"cards": [{"head": f"要点{i+1}", "text": t} for i, t in enumerate(texts[:4])]}
    if layout == "flow":
        return {"steps": texts[:6]}
    if layout == "quote":
        return {"quote": texts[0], "source": ""}
    if layout == "table":
        return {"headers": ["要点", "说明"],
                "rows": [[f"{i+1}", t] for i, t in enumerate(texts[:6])]}
    if layout == "image_text":
        return {"bullets": texts[:5], "image_query": title}
    return {"bullets": texts[:6]}


def theme_from_prompt(prompt: str) -> dict:
    prompt = (prompt or "").strip()
    if has_api_key() and not is_mock():
        system = "你是演示文稿视觉设计专家。只输出 JSON。"
        user = f"""根据风格描述设计一套演示文稿主题色，只输出 JSON：
{{"name": "主题名", "bg": "#RRGGBB", "fg": "#RRGGBB", "primary": "#RRGGBB",
  "accent": "#RRGGBB", "muted": "#RRGGBB", "font": "字体栈",
  "description": "一句风格说明"}}
风格描述：{prompt or "干净、专业的学术汇报"}"""
        raw = chat_json(system, user, temperature=0.5, max_tokens=700)
        if isinstance(raw, dict):
            base = dict(THEMES["white"])
            for key in ("bg", "fg", "primary", "accent", "muted"):
                val = str(raw.get(key, "")).strip()
                if re.fullmatch(r"#[0-9a-fA-F]{6}", val):
                    base[key] = val
            base["name"] = _text(raw.get("name"), 30) or "自定义样板"
            base["description"] = _text(raw.get("description"), 80) or prompt
            base["font"] = _text(raw.get("font"), 80) or base["font"]
            base["id"] = "custom"
            return base

    # Keyword fallback
    table = [
        (r"深色|暗色|科技|赛博|夜", "night"),
        (r"蓝|商务|清爽|企业", "sky"),
        (r"米|学术|复古|人文", "beige"),
        (r"衬线|论文|正式|报告", "serif"),
        (r"绿|自然|环保|教育", "forest"),
    ]
    picked = THEMES["white"]
    for pat, key in table:
        if re.search(pat, prompt):
            picked = THEMES[key]
            break
    theme = dict(picked)
    theme["id"] = "custom"
    theme["name"] = "自定义 · " + picked["name"]
    theme["description"] = prompt or picked["description"]
    return theme


def sample_slides(theme: dict) -> list[dict]:
    themes = dict(theme)
    slides = [
        {"id": "sample-1", "section_id": "sample", "title": "样板预览",
         "layout": "bullets", "content": {
             "bullets": ["这是一套可复用的视觉样板",
                         "主色用于标题与关键强调",
                         "正文保持 1.5 倍行距与充足留白"]},
         "status": "ready"},
        {"id": "sample-2", "section_id": "sample", "title": "数据页：关键指标",
         "layout": "stats", "content": {
             "stats": [{"num": "3×", "label": "内容产出效率"},
                       {"num": "60%", "label": "排版时间下降"},
                       {"num": "2 周", "label": "从框架到成稿"}]},
         "status": "ready"},
        {"id": "sample-3", "section_id": "sample", "title": "对比页：两种做法",
         "layout": "two_col", "content": {
             "left_head": "传统做法", "left": ["模板固定", "内容样式耦合", "修改成本高"],
             "right_head": "结构化做法", "right": ["按页生成", "语义编辑", "可换模板"]},
         "status": "ready"},
    ]
    return slides


def apply_theme(deck: dict, theme_id: str = None, theme_obj: dict = None) -> dict:
    if isinstance(theme_obj, dict):
        base = dict(THEMES["white"])
        base.update({k: theme_obj[k] for k in ("name", "bg", "fg", "primary", "accent", "muted", "font", "description")
                     if k in theme_obj})
        deck["theme"] = "custom"
        deck["theme_name"] = base["name"]
        deck["tokens"] = base
    else:
        theme_id = theme_id if theme_id in THEMES else "white"
        deck["theme"] = theme_id
        deck["theme_name"] = THEMES[theme_id]["name"]
        deck["tokens"] = dict(THEMES[theme_id])
    deck["updated_at"] = now()
    return deck
