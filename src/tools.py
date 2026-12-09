# tools.py
import json
import os
import re
from datetime import datetime
from typing import List, Tuple, Optional
from openai import OpenAI
from config import (
    DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, DEEPSEEK_REASONING_EFFORT, OPENAI_DEFAULT_HEADERS,
    PEXELS_API_KEY, AI_IMAGE_GEN_ENABLED
)
from research import research_topic, web_search, web_fetch, HAS_DDGS
from images import (
    search_image_combined, search_image_combined_meta, download_image,
    extract_image_keywords, collect_user_images, image_to_data_uri,
    generate_ai_image
)

deepseek_client = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL,
    default_headers=OPENAI_DEFAULT_HEADERS
)

# 进度输出钩子：默认打印到控制台；UI 运行时由 agent 替换为事件回调（接收单个字符串）
_progress_hook = print


def _emit(msg):
    _progress_hook(msg)


# Reveal.js CDN（jsdelivr 国内可访问）
REVEAL_CDN = "https://cdn.jsdelivr.net/npm/reveal.js@5.1.0"

# Beamer 主题名 → Reveal.js 主题名（未知值原样透传）
REVEAL_THEME_MAP = {
    "default": "white",
    "madrid": "black",
    "berlin": "league",
    "copenhagen": "sky",
    "warsaw": "night",
    "singapore": "simple",
    "rochester": "serif",
    "annarbor": "moon",
    "antibes": "blood",
    "montpellier": "beige",
    "pittsburgh": "solarized",
}

# LaTeX 字号偏好 → CSS 像素字号
FONT_SIZE_MAP = {
    "10pt": "18px", "11pt": "20px", "12pt": "22px",
    "14pt": "24px", "17pt": "28px", "20pt": "32px",
}

# ---------- 步骤1：生成PPT大纲（不预设帧，只列要点）----------
def generate_ppt_outline(requirement: str, preferences: dict, research_brief: Optional[str] = None) -> str:
    research_section = ""
    if research_brief:
        research_section = f"""

📚 **联网研究参考资料**（务必参考以下真实数据/案例）：
{research_brief}

"""

    prompt = f"""你是一个资深的演示文稿设计专家。请根据以下需求，生成一份**内容足够详细和完整**的PPT大纲。

用户偏好：
- 主题风格：{preferences.get('ppt_theme', 'default')}

需求内容：
{requirement}
{research_section}
要求：
1. 大纲必须包含至少4-6个大节（section），每个大节下列出4-8个核心要点。
2. 每个要点必须是**完整的陈述句**，包含具体的概念、方法、数据或案例。
3. {("如果有参考资料，务必引用其中的具体数据、案例和事实，而非凭空编造。" if research_brief else "")}内容结构需完整：引言/背景（为什么要讲这个）→ 核心内容（拆分多个section，层层递进）→ 案例/应用 → 总结/展望。
4. 要点像备课笔记一样具体。例如不要写"- 监督学习"，要写"- 监督学习使用带标签的训练数据，模型通过学习输入-输出映射关系来进行预测，典型算法包括线性回归和决策树"。
5. 使用以下严格格式输出（方便程序解析）：

# TITLE: [PPT总标题，简洁有力]

## SECTION: [第一节标题]
- 要点1的完整陈述句（1-2句话，包含具体信息）
- 要点2的完整陈述句（1-2句话，包含具体信息）
- 要点3的完整陈述句（1-2句话，包含具体信息）

## SECTION: [第二节标题]
- 要点1的完整陈述句
- 要点2的完整陈述句

6. 仅输出大纲，不要包含任何额外解释。"""

    response = deepseek_client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        reasoning_effort=DEEPSEEK_REASONING_EFFORT,
        extra_body={"thinking": {"type": "enabled"}}
    )
    return response.choices[0].message.content.strip()
# ---------- 解析大纲为结构化数据 ----------
def _parse_outline(outline_text: str) -> Tuple[str, List[dict]]:
    """解析大纲文本，返回 (总标题, [{title, points: [str, ...]}, ...])"""
    lines = outline_text.strip().split('\n')

    title = ""
    sections = []
    current_section = None

    for line in lines:
        line = line.strip()
        if not line:
            continue

        title_match = re.match(r'^#\s*TITLE:\s*(.+)', line, re.IGNORECASE)
        section_match = re.match(r'^##\s*SECTION:\s*(.+)', line, re.IGNORECASE)
        bullet_match = re.match(r'^[-*]\s+(.+)', line)

        if title_match:
            title = title_match.group(1).strip()
        elif section_match:
            current_section = {
                "title": section_match.group(1).strip(),
                "points": []
            }
            sections.append(current_section)
        elif bullet_match and current_section is not None:
            current_section["points"].append(bullet_match.group(1).strip())

    return title, sections


# ---------- 步骤2：为单个section生成HTML幻灯片（自主决定帧数）----------
def _generate_section_html(section: dict, preferences: dict, sec_idx: int, total_sec: int, ppt_title: str, image_path: Optional[str] = None, research_brief: Optional[str] = None, user_images: Optional[List[dict]] = None) -> str:
    """为单个section生成 Reveal.js <section> 块，模型自主决定拆成几帧"""
    points_text = "\n".join([f"  {i+1}. {p}" for i, p in enumerate(section["points"])])

    research_section = ""
    if research_brief:
        research_section = f"""

📚 参考资料（使用其中的真实数据/案例来充实本节）：
{research_brief[:1200]}
"""

    image_instruction = ""
    if user_images:
        img_list = "\n".join([
            f"- {os.path.basename(img['path'])} -- {img['desc']}"
            for img in user_images
        ])
        image_instruction = f"""
用户提供的图片素材（请根据本节主题选择最匹配的1张，如都不匹配可不插入）：

{img_list}

使用方式：在想插入图片的位置，单独写一行占位符 `[IMG:文件名]`（例如 `[IMG:climate_data.jpg]`），程序会自动把它替换为真正的图片。
- **如果没有一张图片与本节内容相关，不要强行插入**"""

    prompt = f"""你是一个HTML/Reveal.js幻灯片专家。请为以下PPT中的**单独一节**生成 Reveal.js 的 <section> 幻灯片块。

PPT总标题：{ppt_title}
当前进度：第 {sec_idx}/{total_sec} 节
本节标题：{section['title']}

本节需要覆盖的要点：
{points_text}
{research_section}
{image_instruction}

核心要求：
1. **内容要详细**：每个要点展开为3-5句的详细说明，添加具体案例、数据或示例。
2. **自主决定帧数**：根据内容量自行决定拆成几帧（通常3-8帧）。复杂要点可以独占一帧，简单要点可以合并。不要让任何一帧的内容溢出幻灯片。
3. **每帧内容适量**：一帧内最多放1-2个主题+展开说明，列表项最多6条。优先用列表而非大段文字。
4. 第一帧必须是节标题+本节概览：<h2>节标题</h2> + 3-5条简短提要的 <ul>。
5. 每帧结构：<section><h2>或<h3>帧标题</h3>...</section>，帧与帧之间换行分隔。
6. 适当使用 <strong> 和 <span class="alert"> 强调关键词。
7. **只输出该节的一系列 <section>...</section> 块**，不要输出 <!DOCTYPE html>、<html>、<head>、<body>、<script> 等外层结构。
8. 不要使用 ```html 代码块包裹，直接输出纯HTML代码。

【版式范式——必须遵守，防止整节都是"标题+段落"】
根据每帧内容的逻辑结构，从以下 5 种版式中选择最合适的一种（样式类已内置，直接使用即可）：

对比帧（两组对立/并列概念比较）：
<section>
<h3>传统方法 vs 大模型</h3>
<div class="two-col">
<div><div class="col-head">传统方法</div><ul><li>要点1</li><li>要点2</li></ul></div>
<div><div class="col-head">大模型</div><ul><li>要点1</li><li>要点2</li></ul></div>
</div>
</section>

时间线帧（按年份/阶段演进）：
<section>
<h3>发展里程碑</h3>
<div class="timeline">
<div class="tl-item"><span class="tl-year">1956年</span><span>达特茅斯会议，AI 学科诞生</span></div>
<div class="tl-item"><span class="tl-year">2012年</span><span>AlexNet 开启深度学习时代</span></div>
</div>
</section>

数据帧（突出关键数字）：
<section>
<h3>规模跃升的关键数据</h3>
<div class="stats">
<div class="stat"><span class="num">1750亿</span><span class="label">GPT-3 参数规模</span></div>
<div class="stat"><span class="num">1亿</span><span class="label">ChatGPT 两个月用户数</span></div>
</div>
</section>

案例帧（结构化案例：背景/方案/结果）：
<section>
<h3>案例：AlphaGo</h3>
<div class="cards">
<div class="card"><div class="card-head">背景</div>围棋复杂度远超国际象棋，传统方法难以突破</div>
<div class="card"><div class="card-head">方案</div>深度网络+蒙特卡洛树搜索+强化学习</div>
<div class="card"><div class="card-head">结果</div>4:1 击败世界冠军李世石</div>
</div>
</section>

流程帧（步骤/流程）：
<section>
<h3>工作流程</h3>
<div class="flow">
<div class="step">搜索资料</div><div class="arrow">→</div><div class="step">生成大纲</div><div class="arrow">→</div><div class="step">逐节展开</div>
</div>
</section>

版式选择规则（必须执行）：
- 每节至少使用 1-2 种特殊版式（时间线/对比/数据/案例/流程），禁止整节全是普通"标题+列表"帧
- 要点含年份/阶段演进 → 必须用时间线帧
- 要点含两组对立或并列概念 → 必须用对比帧
- 要点含关键数字（参数、百分比、规模、金额）→ 用数据帧突出
- 案例/应用类要点 → 用案例卡片帧
- 讲步骤、流程、工作原理 → 用流程帧
- 相邻两帧不使用相同版式"""

    response = deepseek_client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        reasoning_effort=DEEPSEEK_REASONING_EFFORT,
        extra_body={"thinking": {"type": "enabled"}}
    )
    html = response.choices[0].message.content.strip()
    html = re.sub(r"^```html?\n?|```$", "", html)

    # 后处理：替换用户图片占位符 [IMG:文件名] 为 base64 data URI
    if user_images:
        by_name = {os.path.basename(img["path"]): img["path"] for img in user_images}
        for name, path in by_name.items():
            data_uri = image_to_data_uri(path)
            if data_uri:
                html = re.sub(
                    rf"\[IMG:\s*{re.escape(name)}\s*\]",
                    f'<img src="{data_uri}" alt="{name}" style="max-width:60%;max-height:55%;border-radius:8px;">',
                    html
                )

    # 后处理：自动配图插入到第一节（概述帧）之后
    if image_path:
        data_uri = image_to_data_uri(image_path)
        if data_uri:
            image_slide = (
                f'\n<section>\n<h3>{section["title"]}</h3>\n'
                f'<img src="{data_uri}" alt="{section["title"]} 配图" style="max-width:65%;max-height:60%;border-radius:8px;">\n'
                f'</section>'
            )
            if "</section>" in html:
                html = html.replace("</section>", image_slide + "\n</section>", 1)
            else:
                html = html + image_slide

    return html


# ---------- 步骤3：合并所有section为完整 Reveal.js HTML 文档 ----------
def _merge_sections(ppt_title: str, sections_html: List[str], preferences: dict, section_titles: Optional[List[str]] = None) -> str:
    """将所有section的HTML合并为完整的 Reveal.js 幻灯片文档"""
    theme = preferences.get('ppt_theme', 'default')
    font_size = preferences.get('font_size', '11pt')
    include_toc = preferences.get('include_toc', True)

    theme_name = REVEAL_THEME_MAP.get(theme.lower(), theme)
    font_px = FONT_SIZE_MAP.get(font_size, "20px")

    toc_block = ""
    if include_toc and section_titles:
        toc_items = "\n".join(f"<li>{t}</li>" for t in section_titles)
        toc_block = f"""<section>
<h2>目录</h2>
<ul>
{toc_items}
</ul>
</section>

"""

    title_slide = f"""<section>
<h1>{ppt_title}</h1>
<p class="meta">AI Agent 生成 · {datetime.now().strftime('%Y年%m月%d日')}</p>
</section>

{toc_block}"""

    body = "\n\n".join(sections_html)

    document = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{ppt_title}</title>
<link rel="stylesheet" href="{REVEAL_CDN}/dist/reveal.css">
<link rel="stylesheet" href="{REVEAL_CDN}/dist/theme/{theme_name}.css">
<style>
:root {{
  --base-font-size: {font_px};
}}
.reveal {{
  font-size: var(--base-font-size);
  font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif;
}}
.reveal h1, .reveal h2, .reveal h3 {{
  font-weight: 700;
}}
.reveal .alert {{
  color: #e74c3c;
  font-weight: 700;
}}
.reveal .meta {{
  color: #888;
  font-size: 0.6em;
}}
.reveal img {{
  max-width: 80%;
  max-height: 60vh;
  margin: 0 auto;
  display: block;
}}
.reveal table {{
  margin: 0 auto;
  border-collapse: collapse;
  font-size: 0.75em;
}}
.reveal th, .reveal td {{
  border: 1px solid #999;
  padding: 0.4em 0.8em;
}}
.reveal ul, .reveal ol {{
  text-align: left;
  display: inline-block;
}}
.reveal li {{
  margin: 0.35em 0;
  line-height: 1.5;
}}
/* ---- 版式范式工具类 ---- */
.reveal .two-col {{
  display: flex;
  gap: 1.5em;
  justify-content: center;
}}
.reveal .two-col > div {{
  flex: 1;
  text-align: left;
}}
.reveal .col-head {{
  font-weight: 700;
  font-size: 1.05em;
  margin-bottom: 0.5em;
  padding-bottom: 0.25em;
  border-bottom: 3px solid rgba(127, 127, 127, 0.5);
}}
.reveal .timeline {{
  display: inline-block;
  text-align: left;
}}
.reveal .tl-item {{
  display: flex;
  gap: 1em;
  margin: 0.55em 0;
  align-items: baseline;
}}
.reveal .tl-year {{
  font-weight: 700;
  min-width: 5.5em;
  color: #e67e22;
}}
.reveal .stats {{
  display: flex;
  gap: 1.5em;
  justify-content: center;
  flex-wrap: wrap;
}}
.reveal .stat {{
  background: rgba(127, 127, 127, 0.12);
  border-radius: 10px;
  padding: 0.6em 1.2em;
}}
.reveal .stat .num {{
  display: block;
  font-size: 1.8em;
  font-weight: 700;
  color: #e74c3c;
}}
.reveal .stat .label {{
  font-size: 0.7em;
  opacity: 0.85;
}}
.reveal .cards {{
  display: flex;
  gap: 1em;
  justify-content: center;
}}
.reveal .card {{
  flex: 1;
  background: rgba(127, 127, 127, 0.12);
  border: 1px solid rgba(127, 127, 127, 0.3);
  border-radius: 10px;
  padding: 0.6em;
  text-align: left;
}}
.reveal .card-head {{
  font-weight: 700;
  margin-bottom: 0.3em;
  font-size: 0.9em;
}}
.reveal .flow {{
  display: flex;
  gap: 0.8em;
  justify-content: center;
  align-items: center;
  flex-wrap: wrap;
}}
.reveal .step {{
  background: rgba(127, 127, 127, 0.15);
  border-radius: 8px;
  padding: 0.4em 0.9em;
  font-weight: 700;
}}
.reveal .arrow {{
  font-size: 1.3em;
  opacity: 0.6;
}}
</style>
</head>
<body>
<div class="reveal">
<div class="slides">

{title_slide}

{body}

</div>
</div>
<script src="{REVEAL_CDN}/dist/reveal.js"></script>
<script>
Reveal.initialize({{
  hash: true,
  slideNumber: 'c/t',
  transition: 'slide',
  progress: true,
  controls: true,
  width: 1280,
  height: 720
}});
</script>
</body>
</html>"""

    return document


# ---------- 配图：LLM 相关性把关 + AI 文生图兜底 ----------
def _pick_best_image(section: dict, candidates: List[dict], keyword: str = "") -> Optional[int]:
    """LLM 把关：候选图按关键词搜得，从中选出最能代表本节主题的一张；均为搜索噪声时返回 None"""
    alts = [c.get("alt", "").strip() for c in candidates]
    if not any(alts):
        return 0  # 无描述信息可判断，取第一张
    cand_text = "\n".join(f"{i+1}. {a[:120]}" for i, a in enumerate(alts))
    prompt = f"""你是PPT配图审核员。以下候选图是用关键词"{keyword}"搜索得到的，本节主题是"{section['title']}"（要点：{'；'.join(section['points'][:3])}）。

任务：从候选中选出最能代表本节主题的一张（同属一个主题领域即可算相关，例如讲"反向传播算法"时，"神经网络可视化"属于同一领域，应当选用最贴切的一张）。只有当候选图与关键词、主题都明显无关（属于搜索噪声）时才输出 none。

候选图片（编号 + 图片描述）：
{cand_text}

只输出一个编号（1-{len(candidates)}）或 none。"""
    try:
        response = deepseek_client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=500
        )
        text = response.choices[0].message.content.strip().lower()
    except Exception as e:
        _emit(f"   ⚠️ 配图把关调用失败: {e}，取第一张")
        return 0
    if "none" in text:
        return None
    m = re.search(r"\d+", text)
    if m:
        idx = int(m.group(0)) - 1
        if 0 <= idx < len(candidates):
            return idx
    return None


def _make_ai_image_prompt(section: dict, keywords: List[str]) -> str:
    """为 AI 文生图构造英文插画提示词（LLM 基于节主题翻译，关键词作参考）"""
    prompt = f"""将以下PPT小节主题转换为一个英文文生图提示词（扁平矢量插画风格，画面中不要出现任何文字、水印或logo），只输出提示词本身：
小节标题：{section['title']}
要点：{'；'.join(section['points'][:2])}
参考关键词：{', '.join(keywords[:2])}"""
    try:
        response = deepseek_client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=500
        )
        text = response.choices[0].message.content.strip().strip('"')
        if text:
            return text + ", minimalist flat vector illustration, no text, no watermark"
        raise ValueError("empty response")
    except Exception:
        if keywords and re.match(r"^[a-zA-Z0-9 ,'\-]+$", keywords[0]):
            return f"minimalist flat vector illustration about {keywords[0]}, clean background, no text, no watermark"
        return "minimalist flat vector illustration, abstract technology concept, clean background, no text"


# ---------- PPT生成流水线（步骤1+2+3）----------
def generate_ppt_pipeline(requirement: str, preferences: dict) -> str:
    """完整流水线：联网研究 → 大纲 → 关键词提取 → 配图 → 逐节生成 → 合并"""
    # 步骤0：联网研究（如启用）
    research_brief = None
    if preferences.get('enable_web_research', True) and HAS_DDGS:
        research_brief = research_topic(requirement, max_sources=3)

    # 步骤1：生成大纲（注入研究简报）
    _emit("\n📋 步骤 1/3：正在生成详细大纲...")
    outline = generate_ppt_outline(requirement, preferences, research_brief)
    _emit("=" * 50)
    _emit(outline)
    _emit("=" * 50)

    # 解析大纲
    ppt_title, sections = _parse_outline(outline)
    if not sections:
        return "错误：无法解析大纲，请重试。"

    total_points = sum(len(s["points"]) for s in sections)
    _emit(f"\n✅ 解析出 {len(sections)} 个小节，共 {total_points} 个要点（实际帧数由模型自主决定）")

    # 收集图片：用户图片 + 自动搜索
    image_source = preferences.get("image_source", "both")
    section_images = {}     # 自动搜索的图片 {section_index: local_path}
    user_images = []        # 用户提供的图片 [{path, desc}, ...]

    if image_source in ("user", "both"):
        user_images = collect_user_images()
        if user_images:
            _emit(f"\n📁 检测到 {len(user_images)} 张用户图片：")
            for img in user_images:
                _emit(f"   - {os.path.basename(img['path'])}: {img['desc']}")
        elif image_source == "user":
            _emit(f"\n📁 user_images/ 目录为空，无用户图片可用")
            _emit("   提示：将图片放入 user_images/ 目录，并编辑 descriptions.txt 添加描述")

    pexels_available = PEXELS_API_KEY and PEXELS_API_KEY != "YOUR_PEXELS_API_KEY"
    if image_source in ("auto", "both") and (pexels_available or AI_IMAGE_GEN_ENABLED):
        _emit(f"\n🔑 正在为各节提取英文搜索关键词...")
        section_keywords = extract_image_keywords(ppt_title, sections)

        _emit(f"🖼️  正在搜索配图（LLM 相关性把关 + AI 生成兜底）...")
        for i, section in enumerate(sections):
            keywords = section_keywords.get(str(i), []) or [section['title'][:40]]

            # 1) 股票库搜索 + LLM 把关
            chosen = None
            if pexels_available:
                for kw in keywords[:3]:
                    candidates = search_image_combined_meta(kw, max_results=5)
                    if not candidates:
                        _emit(f"   [{i+1}/{len(sections)}] {section['title'][:30]}... -> '{kw}' -> 无搜索结果")
                        continue
                    idx = _pick_best_image(section, candidates, keyword=kw)
                    if idx is None:
                        _emit(f"   [{i+1}/{len(sections)}] {section['title'][:30]}... -> '{kw}' -> 候选图均不相关")
                        continue
                    local_path = download_image(candidates[idx]["url"], save_dir=".")
                    if local_path:
                        chosen = local_path
                        _emit(f"   [{i+1}/{len(sections)}] {section['title'][:30]}... -> '{kw}' -> LLM 选定 {idx+1}/{len(candidates)}")
                        break
                    _emit(f"   [{i+1}/{len(sections)}] {section['title'][:30]}... -> '{kw}' -> 下载失败，尝试下一个关键词")

            # 2) AI 文生图兜底
            if chosen is None and AI_IMAGE_GEN_ENABLED:
                ai_prompt = _make_ai_image_prompt(section, keywords)
                local_path = generate_ai_image(ai_prompt, save_dir=".")
                if local_path:
                    chosen = local_path
                    _emit(f"   [{i+1}/{len(sections)}] {section['title'][:30]}... -> AI 生成插画: '{ai_prompt[:50]}...'")

            if chosen:
                section_images[i] = chosen
            else:
                _emit(f"   [{i+1}/{len(sections)}] {section['title'][:30]}... -> 无合适图片，跳过（宁缺毋滥）")
    elif image_source == "auto" and not pexels_available:
        _emit(f"\n⚠️  未配置 Pexels API Key，跳过图片搜索。")

    # 步骤2：逐节生成（注入研究简报和图片）
    _emit(f"\n📝 步骤 2/3：正在逐节生成详细内容...")
    sections_html = []
    for i, section in enumerate(sections):
        n_points = len(section["points"])
        has_img = "🖼️" if (i in section_images or user_images) else ""
        _emit(f"  生成第 {i+1}/{len(sections)} 节: {section['title']}（{n_points} 个要点）{has_img}...")
        image_path = section_images.get(i)
        html = _generate_section_html(section, preferences, i + 1, len(sections), ppt_title,
                                       image_path, research_brief, user_images)
        sections_html.append(html)

    # 步骤3：合并
    _emit(f"\n🔗 步骤 3/3：正在合并所有章节...")
    final_html = _merge_sections(
        ppt_title, sections_html, preferences,
        section_titles=[s["title"] for s in sections]
    )
    _emit(f"✅ PPT 生成完成！共 {len(sections)} 节。")

    return final_html


# ---------- 讲义生成 ----------
def generate_handout_from_outline(outline: str, preferences: dict) -> str:
    prompt = f"""你是一个HTML文档排版专家。请根据以下讲座/讲义纲要和用户偏好，生成完整的 HTML 讲义文档。

用户偏好：
- 详细程度：{preferences.get('handout_detail', 'medium')}
- 字体大小：{preferences.get('font_size', '11pt')}

纲要内容（Markdown 格式）：
{outline}

要求：
1. 输出完整 HTML 文档（从 <!DOCTYPE html> 到 </html>），lang="zh-CN"，<meta charset="UTF-8">。
2. 在 <head> 内联 <style> 实现 article 排版：内容列最大宽度 800px 居中、中文字体（"Microsoft YaHei", "PingFang SC", sans-serif）、行高 1.8、标题分级样式、列表和表格样式。
3. 讲义包括主标题（<h1>）、作者"AI Agent 生成"、日期（<p class="meta">）。
4. 根据纲要组织章节（<h2>）和子节（<h3>），使用 <ul>/<ol>/<p>/<table> 呈现内容。
5. 详细程度为 brief 时只保留核心条目；medium 时加入简单说明；full 时加入详细解释和示例。
6. 不要使用 ```html 代码块包裹，直接输出纯HTML代码。
"""
    response = deepseek_client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )
    html = response.choices[0].message.content
    html = re.sub(r"^```html?\n?|```$", "", html.strip())
    return html


# ---------- 工具包装类（注入偏好）----------
class AgentTools:
    def __init__(self, preferences: dict):
        self.prefs = preferences

    def generate_ppt(self, outline: str) -> str:
        """根据需求生成完整PPT（三步流水线）"""
        return generate_ppt_pipeline(outline, self.prefs)

    def generate_handout(self, outline: str) -> str:
        return generate_handout_from_outline(outline, self.prefs)

    def get_preferences(self, _: str = "") -> str:
        return json.dumps(self.prefs, indent=2)

    def set_preference(self, key_value: str) -> str:
        try:
            key, value = key_value.split("=", 1)
            key, value = key.strip(), value.strip()
            if key in self.prefs:
                self.prefs[key] = value
                return f"偏好已更新：{key} = {value}"
            else:
                return f"未知的偏好键：{key}。可用键：{list(self.prefs.keys())}"
        except Exception:
            return "格式错误，请使用 key=value，例如 ppt_theme=Madrid"

    def search_image(self, query: str) -> str:
        urls = search_image_combined(query, max_results=3)
        if not urls:
            return json.dumps({"status": "no_results", "urls": []})
        local_paths = []
        for url in urls:
            local = download_image(url, save_dir=".")
            if local:
                local_paths.append(local)
        return json.dumps({"status": "ok", "urls": urls, "local_paths": local_paths})

    def web_search(self, query: str) -> str:
        """联网搜索，返回结果列表"""
        results = web_search(query, max_results=5)
        if not results:
            return json.dumps({"status": "no_results"})
        if "error" in results[0]:
            return json.dumps({"status": "error", "message": results[0]["error"]})
        return json.dumps(results, ensure_ascii=False)

    def web_fetch(self, url: str) -> str:
        """抓取网页正文"""
        content = web_fetch(url.strip(), max_chars=3000)
        return content if content else "[获取失败]"
