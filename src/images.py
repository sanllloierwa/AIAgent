# images.py - 图片相关功能：在线搜索、下载、关键词提取、用户图片收集
import json
import os
import re
import time
import hashlib
import base64
import requests
from typing import List, Optional
from openai import OpenAI
from config import (
    DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, OPENAI_DEFAULT_HEADERS,
    PEXELS_API_KEY, PEXELS_API_URL, PIXABAY_API_KEY, PIXABAY_API_URL,
    POLLINATIONS_IMAGE_URL, POLLINATIONS_TOKEN, USER_IMAGES_DIR
)

deepseek_client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL, default_headers=OPENAI_DEFAULT_HEADERS)

# 进度输出钩子：默认打印到控制台；UI 运行时由 agent 替换为事件回调（接收单个字符串）
_progress_hook = print


def _emit(msg):
    _progress_hook(msg)


# ---------- 在线图片搜索 ----------
def search_image(query: str, max_results: int = 3) -> List[str]:
    """Pexels API 图片搜索"""
    headers = {"Authorization": PEXELS_API_KEY}
    params = {"query": query, "per_page": max_results}
    try:
        response = requests.get(PEXELS_API_URL, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        return [photo['src']['large'] for photo in data.get('photos', [])]
    except Exception as e:
        _emit(f"   Pexels 搜索失败: {e}")
        return []


def search_image_pixabay(query: str, max_results: int = 3) -> List[str]:
    """Pixabay API 图片搜索（备选源）"""
    if not PIXABAY_API_KEY:
        return []
    params = {"key": PIXABAY_API_KEY, "q": query, "per_page": max_results}
    try:
        response = requests.get(PIXABAY_API_URL, params=params)
        response.raise_for_status()
        data = response.json()
        return [hit['largeImageURL'] for hit in data.get('hits', [])]
    except Exception as e:
        _emit(f"   Pixabay 搜索失败: {e}")
        return []


def search_image_combined(query: str, max_results: int = 3) -> List[str]:
    """组合搜索：先 Pexels，无结果则 Pixabay"""
    results = search_image(query, max_results)
    if not results:
        results = search_image_pixabay(query, max_results)
    return results


# ---------- 图片下载 ----------
def download_image(url: str, save_dir: str = ".") -> Optional[str]:
    """下载图片到本地，返回本地文件路径（正斜杠）"""
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        ext = url.split('.')[-1].split('?')[0] or 'jpg'
        if ext not in ('jpg', 'jpeg', 'png', 'gif', 'bmp'):
            ext = 'jpg'
        filename = hashlib.md5(url.encode()).hexdigest()[:12] + '.' + ext
        filepath = os.path.join(save_dir, filename)
        with open(filepath, 'wb') as f:
            f.write(response.content)
        return filepath.replace('\\', '/')
    except Exception as e:
        _emit(f"   ⚠️ 图片下载失败: {e}")
        return None


# ---------- 图片关键词提取（LLM 为所有 section 生成英文搜索词）----------
def _parse_keywords_json(text: str) -> dict:
    """容错解析：剥代码围栏后取第一个完整 JSON 对象（容忍截断尾文本）"""
    text = re.sub(r'^```json\s*|```$', '', text.strip())
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except (json.JSONDecodeError, KeyError, AttributeError):
        return {}


def _extract_keywords_batch(ppt_title: str, sections: List[dict]) -> dict:
    sections_text = "\n".join([
        f"Section {i}: {s['title'][:60]}\n  Key concepts: {'; '.join(s['points'][:3])}"
        for i, s in enumerate(sections)
    ])

    prompt = f"""For each section of a Chinese presentation below, generate 2-3 short English keywords (1-3 words each) that would find relevant stock photos on Pexels.

Presentation topic: {ppt_title[:100]}

{sections_text}

IMPORTANT:
- Focus on concrete, visual nouns (e.g., "robot arm", "team collaboration", "computer code", "city skyline")
- Avoid abstract terms that don't photograph well (not "synergy", "optimization theory")
- Use common English terms that photographers tag their photos with

Return ONLY a valid JSON object (no other text):
{{"0": ["keyword1", "keyword2"], "1": ["keyword1", "keyword2"], ...}}
Map the section index to its keywords array.

JSON:"""

    response = deepseek_client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=1500
    )
    return _parse_keywords_json(response.choices[0].message.content.strip())


def _extract_keywords_single(section: dict) -> list:
    """为单个 section 提取关键词（批量失败时的逐节重试）"""
    prompt = f"""Generate 2-3 short English keywords (1-3 words each) for searching stock photos on Pexels for this presentation section.

Section title: {section['title'][:60]}
Key concepts: {'; '.join(section['points'][:3])}

IMPORTANT: Focus on concrete, visual nouns. Use common English terms that photographers tag their photos with.

Return ONLY a JSON array:
["keyword1", "keyword2"]"""
    try:
        response = deepseek_client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=300
        )
        text = response.choices[0].message.content.strip()
        match = re.search(r'\[.*\]', text, re.DOTALL)
        if not match:
            return []
        return json.loads(match.group(0))
    except (json.JSONDecodeError, KeyError, AttributeError):
        return []


def extract_image_keywords(ppt_title: str, sections: List[dict]) -> dict:
    """批量生成关键词；对解析失败的 section 逐节重试兜底"""
    result = _extract_keywords_batch(ppt_title, sections)
    for i, s in enumerate(sections):
        if str(i) not in result:
            kws = _extract_keywords_single(s)
            if kws:
                result[str(i)] = kws
    return result


# ---------- 带 alt 描述的候选搜索（供 LLM 相关性把关） ----------
def search_image_meta(query: str, max_results: int = 5) -> List[dict]:
    """Pexels 搜索，返回 [{url, alt}, ...]（alt 为图片英文描述）"""
    headers = {"Authorization": PEXELS_API_KEY}
    params = {"query": query, "per_page": max_results}
    try:
        response = requests.get(PEXELS_API_URL, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        return [
            {"url": photo['src']['large'], "alt": photo.get('alt') or ""}
            for photo in data.get('photos', [])
        ]
    except Exception as e:
        _emit(f"   Pexels 搜索失败: {e}")
        return []


def search_image_meta_pixabay(query: str, max_results: int = 5) -> List[dict]:
    """Pixabay 搜索（备选源），tags 作为描述"""
    if not PIXABAY_API_KEY:
        return []
    params = {"key": PIXABAY_API_KEY, "q": query, "per_page": max_results}
    try:
        response = requests.get(PIXABAY_API_URL, params=params)
        response.raise_for_status()
        data = response.json()
        return [
            {"url": hit['largeImageURL'], "alt": hit.get('tags', "")}
            for hit in data.get('hits', [])
        ]
    except Exception as e:
        _emit(f"   Pixabay 搜索失败: {e}")
        return []


def search_image_combined_meta(query: str, max_results: int = 5) -> List[dict]:
    """组合搜索（带描述）：先 Pexels，无结果则 Pixabay"""
    results = search_image_meta(query, max_results)
    if not results:
        results = search_image_meta_pixabay(query, max_results)
    return results


# ---------- AI 文生图（Pollinations，抽象主题兜底） ----------
def generate_ai_image(prompt: str, save_dir: str = ".") -> Optional[str]:
    """调用 Pollinations 文生图 API，按英文提示词生成插画并保存（402 限流时重试一次）"""
    params = "?width=1280&height=720&nologo=true"
    if POLLINATIONS_TOKEN:
        params += f"&token={POLLINATIONS_TOKEN}"
    url = POLLINATIONS_IMAGE_URL + requests.utils.quote(prompt) + params

    last_err = None
    for attempt in range(2):
        try:
            response = requests.get(url, timeout=180)
            response.raise_for_status()
            if not response.content or len(response.content) < 1000:
                _emit("   AI 生成返回空内容")
                return None
            filename = hashlib.md5(prompt.encode()).hexdigest()[:12] + ".jpg"
            filepath = os.path.join(save_dir, filename)
            with open(filepath, 'wb') as f:
                f.write(response.content)
            return filepath.replace('\\', '/')
        except Exception as e:
            last_err = e
            if attempt == 0:
                _emit(f"   ⚠️ AI 生成失败({e})，15秒后重试一次...")
                time.sleep(15)
    _emit(f"   ⚠️ AI 生成图片失败: {last_err}（匿名额度有限，可在 https://pollinations.ai 获取免费 token 后写入 .env 的 POLLINATIONS_TOKEN）")
    return None


# ---------- Base64 编码（HTML data URI 内嵌） ----------
_MIME_MAP = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".png": "image/png", ".gif": "image/gif",
    ".webp": "image/webp", ".svg": "image/svg+xml",
}


def image_to_data_uri(path: str) -> Optional[str]:
    """读取本地图片并编码为 data URI，供 HTML <img src> 内嵌使用"""
    try:
        with open(path, "rb") as f:
            data = base64.b64encode(f.read()).decode("ascii")
        mime = _MIME_MAP.get(os.path.splitext(path)[1].lower(), "image/jpeg")
        return f"data:{mime};base64,{data}"
    except Exception as e:
        _emit(f"   ⚠️ 图片编码失败 {path}: {e}")
        return None


# ---------- 用户本地图片收集 ----------
def collect_user_images() -> List[dict]:
    """扫描 user_images/ 目录，读取 descriptions.txt，返回 [{path, desc}, ...]"""
    images_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), USER_IMAGES_DIR)
    if not os.path.isdir(images_dir):
        return []

    desc_map = {}
    desc_file = os.path.join(images_dir, "descriptions.txt")
    if os.path.exists(desc_file):
        with open(desc_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or ":" not in line:
                    continue
                parts = line.split(":", 1)
                if len(parts) == 2:
                    desc_map[parts[0].strip()] = parts[1].strip()

    valid_exts = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg"}
    result = []
    for fname in sorted(os.listdir(images_dir)):
        ext = os.path.splitext(fname)[1].lower()
        if ext not in valid_exts:
            continue
        full_path = os.path.join(images_dir, fname).replace("\\", "/")
        desc = desc_map.get(fname) or os.path.splitext(fname)[0]
        result.append({"path": full_path, "desc": desc})

    return result
