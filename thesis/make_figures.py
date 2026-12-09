# -*- coding: utf-8 -*-
"""
生成学位论文所需的三张中文学术架构图（Pillow 绘制，2 倍超采样）。

输出：
    thesis/figures/fig1_architecture.png  1800 x 1150
    thesis/figures/fig2_ir_loop.png       1800 x 1000
    thesis/figures/fig3_template.png      1800 x  900

运行：
    <python> thesis/make_figures.py
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- 基本配置
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"      # 微软雅黑 Regular
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"   # 微软雅黑 Bold

NAVY = "#1F4E79"      # 主色
BLUE = "#2E86AB"      # 辅助蓝
ORANGE = "#E67E22"    # 强调橙
LIGHT = "#F4F7FA"     # 浅底
BORDER = "#C9D6E3"    # 边框
TEXT = "#1B2A3A"      # 正文
SECOND = "#5B6B7C"    # 次要文字
WHITE = "#FFFFFF"

S = 2                 # 超采样倍数

SIZE_LABEL = 30       # 层标签
SIZE_TITLE = 30       # 框标题
SIZE_DESC = 24        # 框内说明
SIZE_NOTE = 22        # 注释

REPORT = []           # 文字排版自检记录


# ---------------------------------------------------------------- 画布封装
class Canvas:
    """以“最终像素坐标”作图，内部自动乘以 S 倍超采样。"""

    def __init__(self, w, h, bg=WHITE):
        self.w, self.h = w, h
        self.img = Image.new("RGB", (w * S, h * S), bg)
        self.d = ImageDraw.Draw(self.img)
        self._fonts = {}

    # -- 字体 ---------------------------------------------------------
    def font(self, size, bold=False):
        key = (size, bold)
        if key not in self._fonts:
            path = FONT_BOLD if bold else FONT_REG
            self._fonts[key] = ImageFont.truetype(path, max(1, int(round(size * S))))
        return self._fonts[key]

    def measure(self, text, size, bold=False):
        """返回最终画布上的视觉宽度（像素）。"""
        return self.font(size, bold).getlength(text) / S

    def text_bbox(self, xy, s, size, bold=False, anchor="mm"):
        b = self.d.textbbox((xy[0] * S, xy[1] * S), s, font=self.font(size, bold),
                            anchor=anchor)
        return (b[0] / S, b[1] / S, b[2] / S, b[3] / S)

    # -- 基本图元 -----------------------------------------------------
    def text(self, xy, s, size, bold=False, color=TEXT, anchor="mm"):
        if not s:
            return
        self.d.text((xy[0] * S, xy[1] * S), s, font=self.font(size, bold),
                    fill=color, anchor=anchor)

    def round_rect(self, box, radius=14, fill=None, outline=None, width=2):
        x0, y0, x1, y1 = [v * S for v in box]
        self.d.rounded_rectangle([x0, y0, x1, y1], radius=radius * S,
                                 fill=fill, outline=outline,
                                 width=max(1, int(round(width * S))))

    def line(self, p0, p1, color, width=3):
        self.d.line([p0[0] * S, p0[1] * S, p1[0] * S, p1[1] * S],
                    fill=color, width=max(1, int(round(width * S))))

    def poly(self, pts, color):
        self.d.polygon([(p[0] * S, p[1] * S) for p in pts], fill=color)

    # -- 导出 ---------------------------------------------------------
    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        out = self.img.resize((self.w, self.h), Image.LANCZOS)
        out.save(path, "PNG", optimize=True)
        return out.size


# ---------------------------------------------------------------- 文字排版
PREF_BREAK = set(" /·+→")
INF = 1e12


def _greedy_wrap(cv, text, size, bold, maxw):
    """按测量宽度折行；优先在半角空格 / 斜杠 / 间隔点之后断开。"""
    lines, cur = [], ""
    for ch in text:
        trial = cur + ch
        if not cur or cv.measure(trial, size, bold) <= maxw:
            cur = trial
            continue
        idx = -1
        for i in range(len(cur) - 1, max(0, len(cur) - 12), -1):
            if cur[i] in PREF_BREAK:
                idx = i + 1
                break
        if idx > 0:
            head = cur[:idx].rstrip()
            tail = (cur[idx:] + ch).lstrip()
            if cv.measure(tail, size, bold) <= maxw:
                lines.append(head)
                cur = tail
                continue
        lines.append(cur.rstrip())
        cur = ch
    if cur.strip():
        lines.append(cur.strip())
    return lines


def _ascii_alnum(ch):
    return ch.isascii() and ch.isalnum()


def _balanced_wrap(cv, text, size, bold, maxw, k):
    """在行数固定为 k 的前提下最小化各行宽度平方和，避免“12 / 类”这类断法。"""
    n = len(text)
    wcache = {}

    def width(i, j):
        key = (i, j)
        if key not in wcache:
            wcache[key] = cv.measure(text[i:j].strip(), size, bold)
        return wcache[key]

    def line_cost(i, j):
        w = width(i, j)
        if w > maxw + 0.5:
            return INF
        c = w * w
        if j < n:
            prev, nxt = text[j - 1], text[j]
            if prev in "·/→":
                c -= 2500                      # 优先在分隔符处断行
            elif prev == " ":
                pass
            elif _ascii_alnum(prev) and _ascii_alnum(nxt):
                c += 1e9                       # 不在英文单词 / 数字中间断开
            else:
                c += 20000                     # 尽量避免在词中间断行
        return c

    dp = [[INF] * (n + 1) for _ in range(k + 1)]
    back = [[-1] * (n + 1) for _ in range(k + 1)]
    dp[0][0] = 0.0
    for l in range(1, k + 1):
        for j in range(1, n + 1):
            best, arg = INF, -1
            for i in range(0, j):
                if dp[l - 1][i] >= INF:
                    continue
                c = dp[l - 1][i] + line_cost(i, j)
                if c < best:
                    best, arg = c, i
            dp[l][j] = best
            back[l][j] = arg
    if dp[k][n] >= INF:
        return None
    out, j = [], n
    for l in range(k, 0, -1):
        i = back[l][j]
        out.append(text[i:j].strip())
        j = i
    return list(reversed(out))


def wrap_text(cv, text, size, bold, maxw):
    text = text.strip()
    if cv.measure(text, size, bold) <= maxw:
        return [text]
    lines = _greedy_wrap(cv, text, size, bold, maxw)
    if len(lines) > 1:
        alt = _balanced_wrap(cv, text, size, bold, maxw, len(lines))
        if alt:
            lines = alt
    return lines


def draw_module(cv, box, title, desc=None, tag="", fill=WHITE, outline=BORDER,
                title_color=TEXT, desc_color=SECOND, bw=2, radius=14,
                title_size=SIZE_TITLE, desc_size=SIZE_DESC, pad=16, vpad=8):
    """圆角框 + 居中标题 + 居中说明（自动折行、整体垂直居中）。"""
    x0, y0, x1, y1 = box
    cv.round_rect(box, radius, fill, outline, bw)
    inner_w = (x1 - x0) - 2 * pad
    t_lines = wrap_text(cv, title, title_size, True, inner_w)
    d_lines = []
    if desc:
        for d in (desc if isinstance(desc, (list, tuple)) else [desc]):
            d_lines.extend(wrap_text(cv, d, desc_size, False, inner_w))

    t_lh = title_size + 8
    d_lh = desc_size + 9
    gap = 6
    total = len(t_lines) * t_lh + (gap if d_lines else 0) + len(d_lines) * d_lh
    room = (y1 - y0) - 2 * vpad
    if total > room + 0.5:
        REPORT.append("  !! 垂直溢出 %-14s 需要 %.0f / 可用 %.0f" % (tag, total, room))

    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0 - total / 2.0

    def _fit(line, size, bold, y, kind):
        bb = cv.text_bbox((cx, y), line, size, bold)
        if (bb[0] < x0 + 1 or bb[2] > x1 - 1 or bb[1] < y0 + 1 or bb[3] > y1 - 1):
            REPORT.append("  !! 越界 %-14s %s '%s' bbox=%.0f,%.0f,%.0f,%.0f box=%s"
                          % (tag, kind, line, bb[0], bb[1], bb[2], bb[3],
                             "%.0f,%.0f,%.0f,%.0f" % box))

    for i, ln in enumerate(t_lines):
        y = cy + t_lh * (i + 0.5)
        cv.text((cx, y), ln, title_size, True, title_color)
        _fit(ln, title_size, True, y, "title")
        w = cv.measure(ln, title_size, True)
        if w > inner_w + 0.5:
            REPORT.append("  !! 水平溢出 %-14s '%s' %.0f>%.0f" % (tag, ln, w, inner_w))
    cy += len(t_lines) * t_lh + (gap if d_lines else 0)
    for i, ln in enumerate(d_lines):
        y = cy + d_lh * (i + 0.5)
        cv.text((cx, y), ln, desc_size, False, desc_color)
        _fit(ln, desc_size, False, y, "desc")
        w = cv.measure(ln, desc_size, False)
        if w > inner_w + 0.5:
            REPORT.append("  !! 水平溢出 %-14s '%s' %.0f>%.0f" % (tag, ln, w, inner_w))

    REPORT.append("  %-16s title=%d行 desc=%d行 块高%3.0f/%3.0f" %
                  (tag, len(t_lines), len(d_lines), total, room))


def vlabel(cv, box, chars, size=SIZE_LABEL, color=WHITE, lh=None):
    """竖排文字（逐字堆叠），整体垂直居中。"""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2.0
    lh = lh if lh else size + 4
    total = len(chars) * lh
    cy = (y0 + y1) / 2.0 - total / 2.0
    for i, ch in enumerate(chars):
        cv.text((cx, cy + lh * (i + 0.5)), ch, size, True, color)
    if total > (y1 - y0):
        REPORT.append("  !! 竖标签溢出 '%s' %.0f>%.0f" % (chars, total, y1 - y0))


# ---------------------------------------------------------------- 箭头
def _head(cv, apex, d, head_len, head_w, color):
    bx = apex[0] - d[0] * head_len
    by = apex[1] - d[1] * head_len
    px, py = -d[1], d[0]
    cv.poly([(apex[0], apex[1]),
             (bx + px * head_w / 2.0, by + py * head_w / 2.0),
             (bx - px * head_w / 2.0, by - py * head_w / 2.0)], color)


def arrow(cv, p0, p1, color, width=3, head_len=14, head_w=11, double=False):
    x0, y0 = p0
    x1, y1 = p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2:
        return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    if double:
        s = (x0 + ux * head_len * 0.85, y0 + uy * head_len * 0.85)
        e = (x1 - ux * head_len * 0.85, y1 - uy * head_len * 0.85)
        cv.line(s, e, color, width)
        _head(cv, (x0, y0), (-ux, -uy), head_len, head_w, color)
        _head(cv, (x1, y1), (ux, uy), head_len, head_w, color)
    else:
        e = (x1 - ux * head_len * 0.9, y1 - uy * head_len * 0.9)
        cv.line((x0, y0), e, color, width)
        _head(cv, (x1, y1), (ux, uy), head_len, head_w, color)


def dashed(cv, pts, color, width=3, dash=13, gap=9):
    """虚线折线（Pillow 无 dash 参数，手工切分）。"""
    for a, b in zip(pts[:-1], pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg < 0.5:
            continue
        ux, uy = (b[0] - a[0]) / seg, (b[1] - a[1]) / seg
        t = 0.0
        while t < seg:
            t2 = min(t + dash, seg)
            cv.line((a[0] + ux * t, a[1] + uy * t),
                    (a[0] + ux * t2, a[1] + uy * t2), color, width)
            t = t2 + gap


# ================================================================ 图 1
def fig1():
    """五层总体架构：左竖向层标签 + 右侧模块框 + 层间双向箭头。"""
    REPORT.append("[图1] 1800x1150")
    W, H = 1800, 1150
    cv = Canvas(W, H)

    heights = [170, 170, 220, 170, 170]
    GAP = 34
    top = (H - (sum(heights) + GAP * 4)) / 2.0     # ≈ 57
    band_x0, band_x1 = 50, 1750
    tab_x0, tab_x1 = 58, 156
    mod_x0, mod_x1 = 178, 1728        # 右侧留 22px 内边距，与左侧对称

    layers = [
        ("交互层", 4, [
            ("Web 编辑器", "双击改字/拖拽/属性面板"),
            ("实时预览", "Reveal.js/沙箱"),
            ("样板库", "参考图归纳/内置模板"),
            ("版本历史", "撤销/回滚"),
        ]),
        ("服务层", 3, [
            ("API 网关与会话", "FastAPI/鉴权"),
            ("任务编排", "SSE 流式/并发/取消"),
            ("存储与权限", "SQLite/素材/用户"),
        ]),
        ("核心能力层", 4, [
            ("内容生成", "RAG/大纲/分页规划"),
            ("样板归纳", "VLM+OCR/设计令牌"),
            ("编辑引擎", "NL→语义操作/IR Patch"),
            ("校验修复", "溢出/对比度/自动修复"),
        ]),
        ("渲染层", 3, [
            ("HTML 渲染", "Reveal.js/响应式"),
            ("PPTX 渲染", "python-pptx/原生可编辑"),
            ("PDF/PNG", "Chromium 导出"),
        ]),
        ("数据层", 4, [
            ("Deck IR", "唯一真源"),
            ("模板包", "theme.json/layouts"),
            ("素材库", "图片/字体/版权"),
            ("版本库", "快照/操作日志"),
        ]),
    ]

    # 1) 层带
    y = top
    bands = []
    for h in heights:
        bands.append((y, y + h))
        y += h + GAP
    for by0, by1 in bands:
        cv.round_rect((band_x0, by0, band_x1, by1), 14, LIGHT, BORDER, 2)

    # 2) 层标签 + 模块框
    for i, ((label, n, mods), (by0, by1)) in enumerate(zip(layers, bands)):
        cv.round_rect((tab_x0, by0 + 8, tab_x1, by1 - 8), 10, NAVY, None, 0)
        vlabel(cv, (tab_x0, by0 + 8, tab_x1, by1 - 8), label, SIZE_LABEL, WHITE)

        bw_gap = 22
        box_w = (mod_x1 - mod_x0 - bw_gap * (n - 1)) / float(n)
        vpad = 32 if i == 2 else 22     # 核心能力层框略高
        box_y0, box_y1 = by0 + vpad, by1 - vpad
        for j, (t, d) in enumerate(mods):
            bx0 = mod_x0 + j * (box_w + bw_gap)
            draw_module(cv, (bx0, box_y0, bx0 + box_w, box_y1), t, d,
                        tag="图1-L%d-%d" % (i + 1, j + 1), bw=2)

    # 3) 层间双向箭头（水平中心）
    ax = (mod_x0 + mod_x1) / 2.0
    for k in range(len(bands) - 1):
        y_from = bands[k][1] - 8
        y_to = bands[k + 1][0] + 8
        arrow(cv, (ax, y_from), (ax, y_to), NAVY, width=3,
              head_len=10, head_w=9, double=True)

    out = os.path.join(OUT_DIR, "fig1_architecture.png")
    size = cv.save(out)
    REPORT.append("  -> %s %dx%d" % (out, size[0], size[1]))


# ================================================================ 图 2
def fig2():
    """以 Slide IR 为中心的生成—编辑—渲染闭环。"""
    REPORT.append("[图2] 1800x1000")
    cv = Canvas(1800, 1000)

    cx = 900
    center = (cx - 220, 360, cx + 220, 580)          # 440 x 220
    top_box = (cx - 270, 55, cx + 270, 205)          # 540 x 150
    bottom_box = (cx - 300, 780, cx + 300, 912)      # 600 x 132
    right_box = (1240, 365, 1745, 575)               # 505 x 210
    left_boxes = [(55, 256, 465, 368), (55, 412, 465, 524), (55, 568, 465, 680)]

    # 中心框（唯一真源）
    cv.round_rect(center, 16, NAVY, NAVY, 2)
    cv.text((cx, 360 + 52), "Slide IR", 40, True, WHITE)
    cv.text((cx, 360 + 108), "唯一真源", 28, True, WHITE)
    cv.text((cx, 360 + 162), "语义槽位 + 画布覆盖", SIZE_DESC, False, "#D8E2EC")

    # 上：多模态生成
    draw_module(cv, top_box, "多模态生成", "图 + 文 → 大纲 → 分页 → IR",
                tag="图2-上", bw=2)
    arrow(cv, (cx, top_box[3]), (cx, center[1]), BLUE, 3, 15, 11)

    # 左：三类编辑入口
    left_spec = [
        ("直接操作", "双击改字 · 拖拽 · 换版式"),
        ("自然语言", "指令 → 语义操作 → Patch"),
        ("高级模式", "HTML / Markdown"),
    ]
    hit_y = [402, 470, 538]
    for i, (box, (t, d)) in enumerate(zip(left_boxes, left_spec)):
        draw_module(cv, box, t, d, tag="图2-左%d" % (i + 1), bw=2)
        p0 = (box[2], (box[1] + box[3]) / 2.0)
        p1 = (center[0], hit_y[i])
        arrow(cv, p0, p1, BLUE, 3, 14, 10)
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
        nx, ny = uy, -ux                     # 指向斜线上方
        mx = (p0[0] + p1[0]) / 2.0 + nx * 24
        my = (p0[1] + p1[1]) / 2.0 + ny * 24
        cv.text((mx, my), "编辑", SIZE_NOTE, False, BLUE)

    # 右：渲染与导出
    draw_module(cv, right_box, "渲染与导出", ["HTML / Reveal.js", "PPTX / PDF / PNG"],
                tag="图2-右", bw=2)
    arrow(cv, (center[2], 470), (right_box[0], 470), ORANGE, 3, 15, 11)

    # 下：校验与版本（双向）
    draw_module(cv, bottom_box, "校验与版本", "溢出 · 对比度 · 撤销",
                tag="图2-下", bw=2)
    arrow(cv, (cx, center[3]), (cx, bottom_box[1]), BLUE, 3, 15, 11, double=True)

    # 右下角注释（带橙色装饰条）
    note = "所有修改只作用于 IR，不直接改渲染产物"
    nw = cv.measure(note, SIZE_NOTE)
    cv.text((1745, 945), note, SIZE_NOTE, False, SECOND, anchor="rm")
    cv.d.rectangle([(1745 - nw - 16) * S, 933 * S, (1745 - nw - 10) * S, 957 * S],
                   fill=ORANGE)

    out = os.path.join(OUT_DIR, "fig2_ir_loop.png")
    size = cv.save(out)
    REPORT.append("  -> %s %dx%d" % (out, size[0], size[1]))


# ================================================================ 图 3
def fig3():
    """图 + 文驱动的样板归纳流程（S 形八步）。"""
    REPORT.append("[图3] 1800x900")
    cv = Canvas(1800, 900)

    BW, BH = 380, 140
    xs = [80, 500, 920, 1340]
    y1 = 160
    y2 = 555

    r1 = [("输入", "1–5 张参考页 + 品牌/风格文本"),
          ("预处理与校正", "幻灯片区域检测 · 透视校正"),
          ("视觉解析", "VLM 元素识别 + OCR + 取色"),
          ("布局抽象", "元素框归一化 · 12 类布局原型匹配")]
    r2 = [("人工确认与微调", "并排对比 · 调整配色/字体"),
          ("样板渲染", "示例页预览 · 置信度评分"),
          ("模板包", "theme.json + layouts/*.json"),
          ("设计令牌归纳", "主/辅/强调色 · 字号阶 · 间距圆角")]

    boxes1 = [(x, y1, x + BW, y1 + BH) for x in xs]
    boxes2 = [(x, y2, x + BW, y2 + BH) for x in xs]

    for i, (box, (t, d)) in enumerate(zip(boxes1, r1)):
        draw_module(cv, box, t, d, tag="图3-1-%d" % (i + 1), bw=2)
    for i, (box, (t, d)) in enumerate(zip(boxes2, r2)):
        draw_module(cv, box, t, d, tag="图3-2-%d" % (i + 1), bw=2)

    # 第一行：左 -> 右
    for i in range(3):
        y = y1 + BH / 2.0
        arrow(cv, (boxes1[i][2], y), (boxes1[i + 1][0], y), BLUE, 3, 12, 10)

    # 右上 -> 右下
    dx = boxes1[3][0] + BW / 2.0
    arrow(cv, (dx, boxes1[3][3] + 4), (dx, boxes2[3][1] - 4), BLUE, 3, 14, 11)

    # 第二行：右 -> 左
    for i in (3, 2, 1):
        y = y2 + BH / 2.0
        arrow(cv, (boxes2[i][0], y), (boxes2[i - 1][2], y), BLUE, 3, 12, 10)

    # 人工确认 -> 设计令牌（虚线回退）
    p_start = (370, boxes2[0][3] + 4)
    p_mid = (370, 805)
    p_end = (boxes2[3][0] + BW / 2.0, 805)
    dashed(cv, [p_start, p_mid, p_end], ORANGE, 3, 13, 9)
    arrow(cv, (p_end[0], p_mid[1]), (p_end[0], boxes2[3][3] + 5), ORANGE, 3, 13, 10)
    cv.text((955, 777), "不满意则回退调整", SIZE_NOTE, False, ORANGE)

    # 关键指标
    cv.text((xs[3] + 10, 318), "布局 IoU", SIZE_NOTE, False, BLUE, anchor="lm")
    cv.text((xs[3] + 10, 712), "色差 ΔE00", SIZE_NOTE, False, BLUE, anchor="lm")
    cv.text((xs[0] + 10, 712), "人工相似度评分", SIZE_NOTE, False, BLUE, anchor="lm")

    out = os.path.join(OUT_DIR, "fig3_template.png")
    size = cv.save(out)
    REPORT.append("  -> %s %dx%d" % (out, size[0], size[1]))


# ---------------------------------------------------------------- 入口
def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    fig1()
    fig2()
    fig3()
    print("文字排版自检：")
    print("\n".join(REPORT))


if __name__ == "__main__":
    main()
