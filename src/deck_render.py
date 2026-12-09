# -*- coding: utf-8 -*-
"""Render a deck JSON to a standalone Reveal.js HTML document."""
from __future__ import annotations

import html
from datetime import datetime

REVEAL_CDN = "https://cdn.jsdelivr.net/npm/reveal.js@5.1.0"


def esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _tokens_style(tokens: dict) -> str:
    return (
        f"--bg:{esc(tokens.get('bg', '#ffffff'))};"
        f"--fg:{esc(tokens.get('fg', '#1b2a3a'))};"
        f"--primary:{esc(tokens.get('primary', '#1f4e79'))};"
        f"--accent:{esc(tokens.get('accent', '#e67e22'))};"
        f"--muted:{esc(tokens.get('muted', '#6b7a8c'))};"
        f"--font:{esc(tokens.get('font', 'Microsoft YaHei, sans-serif'))};"
    )


def _cover(deck: dict) -> str:
    return f"""<section class="cover">
  <p class="kicker">PRESENTATION</p>
  <h1>{esc(deck.get('title'))}</h1>
  <p class="subtitle">{esc(deck.get('subtitle'))}</p>
  <p class="meta">MajorAgent · {datetime.now().strftime('%Y 年 %m 月')}</p>
</section>"""


def _slide_head(deck: dict, slide: dict, index: int) -> str:
    section = next((s.get("title", "") for s in deck.get("sections", [])
                    if s.get("id") == slide.get("section_id")), "")
    return f"""<div class="slide-head"><span>{esc(section)}</span><span>{index:02d}</span></div>"""


def _body(slide: dict) -> str:
    layout = slide.get("layout", "bullets")
    c = slide.get("content") or {}
    if layout == "two_col":
        left = "".join(f"<li>{esc(x)}</li>" for x in c.get("left", []))
        right = "".join(f"<li>{esc(x)}</li>" for x in c.get("right", []))
        return f"""<div class="two-col">
  <div><div class="col-head">{esc(c.get('left_head'))}</div><ul>{left}</ul></div>
  <div><div class="col-head">{esc(c.get('right_head'))}</div><ul>{right}</ul></div>
</div>"""
    if layout == "timeline":
        items = "".join(
            f'<div class="tl-item"><span class="tl-year">{esc(x.get("year"))}</span>'
            f'<span>{esc(x.get("text"))}</span></div>'
            for x in c.get("items", []))
        return f'<div class="timeline">{items}</div>'
    if layout == "stats":
        stats = "".join(
            f'<div class="stat"><span class="num">{esc(x.get("num"))}</span>'
            f'<span class="label">{esc(x.get("label"))}</span></div>'
            for x in c.get("stats", []))
        return f'<div class="stats">{stats}</div>'
    if layout == "cards":
        cards = "".join(
            f'<div class="card"><div class="card-head">{esc(x.get("head"))}</div>'
            f'<div>{esc(x.get("text"))}</div></div>'
            for x in c.get("cards", []))
        return f'<div class="cards">{cards}</div>'
    if layout == "flow":
        steps = []
        for i, step in enumerate(c.get("steps", [])):
            if i:
                steps.append('<div class="arrow">→</div>')
            steps.append(f'<div class="step">{esc(step)}</div>')
        return f'<div class="flow">{"".join(steps)}</div>'
    if layout == "quote":
        return (f'<blockquote class="quote">“{esc(c.get("quote"))}”'
                f'<div class="source">—— {esc(c.get("source"))}</div></blockquote>')
    if layout == "table":
        headers = "".join(f"<th>{esc(x)}</th>" for x in c.get("headers", []))
        rows = "".join(
            "<tr>" + "".join(f"<td>{esc(x)}</td>" for x in row) + "</tr>"
            for row in c.get("rows", []))
        return f'<table><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table>'
    if layout == "image_text":
        bullets = "".join(f"<li>{esc(x)}</li>" for x in c.get("bullets", []))
        query = esc(c.get("image_query") or slide.get("title"))
        return f"""<div class="image-text">
  <div class="image-copy"><ul>{bullets}</ul></div>
  <div class="image-ph"><span>配图占位</span><small>{query}</small></div>
</div>"""
    bullets = "".join(f"<li>{esc(x)}</li>" for x in c.get("bullets", []))
    return f'<ul class="bullets">{bullets}</ul>'


def render_slide(deck: dict, slide: dict, index: int) -> str:
    return f"""<section class="slide layout-{esc(slide.get('layout', 'bullets'))}">
  {_slide_head(deck, slide, index)}
  <h2>{esc(slide.get('title'))}</h2>
  <div class="slide-body">{_body(slide)}</div>
</section>"""


CSS = """
:root { color-scheme: light; }
html, body { margin: 0; padding: 0; background: #0b1220; }
.reveal { font-family: var(--font); background: var(--bg); color: var(--fg); }
.reveal .slides { text-align: left; }
.reveal .slides section {
  box-sizing: border-box; height: 720px; padding: 46px 64px 42px;
  background: var(--bg); color: var(--fg); text-align: left;
}
.reveal h1, .reveal h2, .reveal h3 { color: var(--primary); font-family: var(--font);
  text-transform: none; letter-spacing: 0; margin: 0; }
.reveal h2 { font-size: 38px; line-height: 1.2; margin: 18px 0 24px; font-weight: 700; }
.reveal p, .reveal li { font-size: 23px; line-height: 1.55; }
.reveal .slide-head {
  display: flex; justify-content: space-between; align-items: center;
  font-size: 13px; letter-spacing: .08em; text-transform: uppercase;
  color: var(--muted); border-bottom: 1px solid rgba(127,127,127,.25);
  padding-bottom: 10px;
}
.reveal .cover { display: flex; flex-direction: column; justify-content: center;
  align-items: flex-start; }
.reveal .cover h1 { font-size: 62px; line-height: 1.15; max-width: 1000px; }
.reveal .cover .kicker { color: var(--accent); font-size: 15px; letter-spacing: .18em;
  font-weight: 700; margin: 0 0 18px; }
.reveal .cover .subtitle { color: var(--muted); font-size: 26px; margin: 18px 0 0; }
.reveal .cover .meta { color: var(--muted); font-size: 16px; margin-top: 40px; }
.reveal .bullets { display: block; margin: 0; padding-left: 26px; max-width: 1050px; }
.reveal .bullets li { margin: 14px 0; }
.reveal .two-col { display: flex; gap: 36px; align-items: flex-start; }
.reveal .two-col > div { flex: 1; }
.reveal .col-head { font-size: 22px; font-weight: 700; color: var(--primary);
  border-bottom: 3px solid var(--accent); padding-bottom: 8px; margin-bottom: 12px; }
.reveal .two-col ul { margin: 0; padding-left: 22px; }
.reveal .timeline { display: flex; flex-direction: column; gap: 16px; max-width: 1000px; }
.reveal .tl-item { display: flex; gap: 18px; align-items: baseline; }
.reveal .tl-year { min-width: 120px; color: var(--accent); font-weight: 700; font-size: 24px; }
.reveal .stats { display: flex; gap: 26px; flex-wrap: wrap; margin-top: 30px; }
.reveal .stat { flex: 1; min-width: 180px; padding: 26px 22px; border-radius: 14px;
  background: rgba(127,127,127,.10); border: 1px solid rgba(127,127,127,.18); }
.reveal .stat .num { display: block; font-size: 48px; font-weight: 800; color: var(--accent); }
.reveal .stat .label { display: block; font-size: 17px; color: var(--muted); margin-top: 8px; }
.reveal .cards { display: flex; gap: 18px; margin-top: 26px; }
.reveal .card { flex: 1; padding: 22px; border-radius: 14px; background: rgba(127,127,127,.10);
  border: 1px solid rgba(127,127,127,.18); font-size: 19px; }
.reveal .card-head { font-weight: 700; color: var(--primary); margin-bottom: 8px; }
.reveal .flow { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-top: 40px; }
.reveal .step { padding: 18px 22px; border-radius: 12px; background: rgba(127,127,127,.12);
  font-weight: 700; font-size: 20px; }
.reveal .arrow { color: var(--accent); font-size: 26px; }
.reveal .quote { margin: 30px 0 0; padding: 24px 30px; border-left: 6px solid var(--accent);
  background: rgba(127,127,127,.08); font-size: 30px; line-height: 1.5; }
.reveal .quote .source { margin-top: 16px; font-size: 17px; color: var(--muted); }
.reveal table { width: 100%; border-collapse: collapse; font-size: 18px; margin-top: 20px; }
.reveal th, .reveal td { border: 1px solid rgba(127,127,127,.35); padding: 10px 12px; text-align: left; }
.reveal th { background: rgba(127,127,127,.12); color: var(--primary); }
.reveal .image-text { display: flex; gap: 28px; align-items: stretch; margin-top: 16px; }
.reveal .image-copy { flex: 1.1; }
.reveal .image-copy ul { margin: 0; padding-left: 24px; }
.reveal .image-ph { flex: .9; min-height: 300px; border-radius: 16px; display: flex;
  flex-direction: column; justify-content: center; align-items: center; color: #fff;
  background: linear-gradient(135deg, var(--primary), var(--accent)); }
.reveal .image-ph span { font-size: 22px; font-weight: 700; }
.reveal .image-ph small { opacity: .85; margin-top: 8px; }
"""


def render_reveal_html(deck: dict) -> str:
    slides = "\n".join(render_slide(deck, s, i + 1)
                       for i, s in enumerate(deck.get("slides", [])))
    title = esc(deck.get("title", "演示文稿"))
    style = _tokens_style(deck.get("tokens", {}))
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<link rel="stylesheet" href="{REVEAL_CDN}/dist/reveal.css">
<style>
:root {{ {style} }}
{CSS}
</style>
</head>
<body>
<div class="reveal">
<div class="slides">
{_cover(deck)}
{slides}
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
