# -*- coding: utf-8 -*-
"""MajorAgent Studio: a small stdlib web app for hierarchical deck generation/editing.

Run:
    python src/webapp.py
    DECK_MOCK=1 python src/webapp.py   # offline demo, no LLM calls

Open http://127.0.0.1:7861
"""
from __future__ import annotations

import importlib.util
import json
import mimetypes
import os
import re
import shutil
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlparse

SRC_DIR = Path(__file__).resolve().parent
ROOT = SRC_DIR.parent
WEB_DIR = SRC_DIR / "webui"
DECKS_DIR = ROOT / "decks"
DECKS_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(SRC_DIR))

import deck_engine as engine  # noqa: E402
import deck_render  # noqa: E402

_LOCK = threading.RLock()


# ----------------------------- storage -----------------------------
def _deck_path(deck_id: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", deck_id or ""):
        raise ValueError("invalid deck id")
    return DECKS_DIR / f"{deck_id}.json"


def load_deck(deck_id: str) -> dict:
    path = _deck_path(deck_id)
    if not path.exists():
        raise FileNotFoundError("deck not found")
    with _LOCK:
        return json.loads(path.read_text(encoding="utf-8"))


def save_deck(deck: dict) -> None:
    deck["updated_at"] = engine.now()
    path = _deck_path(deck["id"])
    tmp = path.with_suffix(".json.tmp")
    data = json.dumps(deck, ensure_ascii=False, indent=2)
    with _LOCK:
        tmp.write_text(data, encoding="utf-8")
        os.replace(tmp, path)


def list_decks() -> list[dict]:
    items = []
    for path in sorted(DECKS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            deck = json.loads(path.read_text(encoding="utf-8"))
            items.append({
                "id": deck.get("id"),
                "title": deck.get("title"),
                "updated_at": deck.get("updated_at"),
                "slide_count": len(deck.get("slides", [])),
                "ready_count": sum(1 for s in deck.get("slides", []) if s.get("status") == "ready"),
            })
        except Exception:
            continue
    return items


# ----------------------------- deck helpers -----------------------------
def find_slide(deck: dict, slide_id: str) -> dict | None:
    return next((s for s in deck.get("slides", []) if s.get("id") == slide_id), None)


def find_section(deck: dict, section_id: str) -> dict | None:
    return next((s for s in deck.get("sections", []) if s.get("id") == section_id), None)


def add_slide(deck: dict, section_id: str, title: str = "新页面") -> dict:
    if not find_section(deck, section_id):
        raise ValueError("section not found")
    slide = {
        "id": engine.uid("sl"),
        "section_id": section_id,
        "title": title,
        "layout": "bullets",
        "content": engine.empty_content("bullets"),
        "notes": "",
        "status": "empty",
        "updated_at": engine.now(),
    }
    idxs = [i for i, s in enumerate(deck["slides"]) if s.get("section_id") == section_id]
    if idxs:
        deck["slides"].insert(max(idxs) + 1, slide)
    else:
        # insert after the last slide of the previous section, else at the top
        sec_ids = [s["id"] for s in deck.get("sections", [])]
        pos = sec_ids.index(section_id)
        if pos == 0:
            insert_at = 0
        else:
            prev = sec_ids[pos - 1]
            prev_idxs = [i for i, s in enumerate(deck["slides"]) if s.get("section_id") == prev]
            insert_at = (max(prev_idxs) + 1) if prev_idxs else 0
        deck["slides"].insert(insert_at, slide)
    save_deck(deck)
    return slide


def normalize_deck_payload(deck: dict) -> dict:
    if not isinstance(deck, dict):
        raise ValueError("deck must be an object")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", str(deck.get("id", ""))):
        raise ValueError("invalid deck id")
    sections = deck.get("sections")
    slides = deck.get("slides")
    if not isinstance(sections, list) or not isinstance(slides, list):
        raise ValueError("invalid sections/slides")
    section_ids = {s.get("id") for s in sections}
    if not section_ids:
        raise ValueError("deck needs at least one section")
    for slide in slides:
        if slide.get("section_id") not in section_ids:
            slide["section_id"] = sections[0]["id"]
        if slide.get("layout") not in engine.LAYOUTS:
            slide["layout"] = "bullets"
        slide["content"] = engine.normalize_content(slide["layout"], slide.get("content"))
        slide["title"] = str(slide.get("title", ""))[:80]
        slide["notes"] = str(slide.get("notes", ""))[:400]
        slide.setdefault("status", "ready" if engine.slide_has_content(slide) else "empty")
    return deck


def select_slides(deck: dict, target: str) -> list[dict]:
    if target.startswith("section:"):
        sid = target.split(":", 1)[1]
        return [s for s in deck["slides"] if s.get("section_id") == sid and s.get("status") != "ready"]
    if target.startswith("slide:"):
        sid = target.split(":", 1)[1]
        slide = find_slide(deck, sid)
        return [slide] if slide else []
    return [s for s in deck["slides"] if s.get("status") != "ready"]


# ----------------------------- HTTP handler -----------------------------
class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "MajorAgentStudio/1.0"

    def log_message(self, fmt, *args):
        # keep the console readable during generation
        print("[web] " + (fmt % args), file=sys.stderr)

    # ---------- low-level ----------
    def _send(self, status: int, body: bytes, content_type: str,
              extra: dict | None = None, attachment: str | None = None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if attachment:
            # HTTP headers must be latin-1; expose the Chinese filename via RFC 5987.
            encoded = quote(attachment, safe="")
            fallback = "deck" + (Path(attachment).suffix or "")
            self.send_header(
                "Content-Disposition",
                f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{encoded}",
            )
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _error(self, status, message):
        self._json({"error": message}, status=status)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            raise ValueError("请求体不是合法 JSON")

    def _file(self, path: Path, content_type: str | None = None):
        if not path.exists() or not path.is_file():
            self._error(404, "not found")
            return
        content_type = content_type or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        self._send(200, path.read_bytes(), content_type + ("; charset=utf-8" if content_type.startswith("text/") or content_type in ("application/javascript", "text/css") else ""))

    def _sse_start(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache, no-transform")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

    def _sse(self, event: str, data: dict):
        payload = f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
        self.wfile.write(payload.encode("utf-8"))
        self.wfile.flush()

    # ---------- GET ----------
    def do_GET(self):
        try:
            parsed = urlparse(self.path)
            path = parsed.path
            if path in ("/", "/index.html"):
                self._file(WEB_DIR / "index.html", "text/html")
                return
            if path.startswith("/static/"):
                rel = path[len("/static/"):]
                target = (WEB_DIR / rel).resolve()
                if not str(target).startswith(str(WEB_DIR.resolve())):
                    self._error(403, "forbidden")
                    return
                self._file(target)
                return
            if path == "/api/health":
                self._json({"ok": True, "mock": engine.is_mock(),
                            "llm": engine.has_api_key(),
                            "pptx": importlib.util.find_spec("pptx") is not None})
                return
            if path == "/api/templates":
                themes = []
                for tid, t in engine.THEMES.items():
                    item = {"id": tid}
                    item.update(t)
                    themes.append(item)
                self._json({"themes": themes})
                return

            m = re.fullmatch(r"/api/templates/([A-Za-z0-9_-]+)/sample", path)
            if m:
                tid = m.group(1)
                theme = dict(engine.THEMES.get(tid, engine.THEMES["white"]))
                theme["id"] = tid
                self._json({"theme": theme, "slides": engine.sample_slides(theme)})
                return

            if path == "/api/decks":
                self._json({"decks": list_decks()})
                return

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)", path)
            if m:
                self._json({"deck": load_deck(m.group(1))})
                return

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/export", path)
            if m:
                deck = load_deck(m.group(1))
                html_doc = deck_render.render_reveal_html(deck)
                safe = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", deck.get("title", "deck"))[:40]
                self._send(200, html_doc.encode("utf-8"), "text/html; charset=utf-8",
                           attachment=f"{safe or 'deck'}.html")
                return

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/export\.pptx", path)
            if m:
                deck = load_deck(m.group(1))
                if importlib.util.find_spec("pptx") is None:
                    self._error(500, "PPTX 导出需要 python-pptx：请先执行 pip install python-pptx")
                    return
                # Import lazily: the rest of Studio still runs with the stdlib only.
                import deck_render_pptx  # noqa: PLC0415

                data = deck_render_pptx.render_pptx(deck)
                safe = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", deck.get("title", "deck"))[:40]
                self._send(
                    200,
                    data,
                    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                    attachment=f"{safe or 'deck'}.pptx",
                )
                return

            self._error(404, "not found")
        except FileNotFoundError:
            self._error(404, "deck not found")
        except Exception as exc:
            traceback.print_exc()
            self._error(500, str(exc))

    # ---------- POST ----------
    def do_POST(self):
        try:
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/api/decks":
                body = self._read_json()
                requirement = str(body.get("requirement", "")).strip()
                if not requirement:
                    self._error(400, "请先输入演示主题或需求")
                    return
                n = int(body.get("sections", 5) or 5)
                theme_id = str(body.get("theme", "white") or "white")
                deck = engine.create_deck(requirement, max(3, min(6, n)), theme_id)
                save_deck(deck)
                self._json({"deck": deck})
                return

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/generate", path)
            if m:
                self._handle_generate(m.group(1))
                return

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/sections", path)
            if m:
                deck = load_deck(m.group(1))
                body = self._read_json()
                title = str(body.get("title", "")).strip()[:40]
                if not title:
                    self._error(400, "章节标题不能为空")
                    return
                sec = {"id": engine.uid("sec"), "title": title}
                deck["sections"].append(sec)
                save_deck(deck)
                slide = add_slide(deck, sec["id"], "新页面")
                self._json({"deck": load_deck(deck["id"]), "section": sec, "slide": slide})
                return

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/slides", path)
            if m:
                deck = load_deck(m.group(1))
                body = self._read_json()
                section_id = str(body.get("section_id", "")).strip()
                slide = add_slide(deck, section_id)
                self._json({"deck": load_deck(deck["id"]), "slide": slide})
                return

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/slides/([A-Za-z0-9_-]+)/layout", path)
            if m:
                deck = load_deck(m.group(1))
                slide = find_slide(deck, m.group(2))
                if not slide:
                    self._error(404, "slide not found")
                    return
                body = self._read_json()
                layout = str(body.get("layout", "bullets"))
                new_slide = engine.convert_layout(slide, layout)
                slide.update(new_slide)
                save_deck(deck)
                self._json({"deck": deck, "slide": slide})
                return

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/slides/([A-Za-z0-9_-]+)/nl-edit", path)
            if m:
                deck = load_deck(m.group(1))
                slide = find_slide(deck, m.group(2))
                if not slide:
                    self._error(404, "slide not found")
                    return
                body = self._read_json()
                instruction = str(body.get("instruction", "")).strip()
                result = engine.edit_slide_nl(deck, slide, instruction)
                theme_id = result.get("theme")
                if theme_id:
                    engine.apply_theme(deck, theme_id=theme_id)
                if result.get("slide") is not slide:
                    slide.update(result["slide"])
                    save_deck(deck)
                elif theme_id:
                    save_deck(deck)
                self._json({
                    "deck": deck, "slide": slide,
                    "message": result.get("message", "已更新"),
                    "mode": result.get("mode", "llm"),
                    "theme": theme_id,
                })
                return

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/slides/([A-Za-z0-9_-]+)/move", path)
            if m:
                deck = load_deck(m.group(1))
                slide = find_slide(deck, m.group(2))
                if not slide:
                    self._error(404, "slide not found")
                    return
                body = self._read_json()
                direction = body.get("direction", "up")
                idxs = [i for i, s in enumerate(deck["slides"]) if s.get("section_id") == slide["section_id"]]
                pos = idxs.index(deck["slides"].index(slide))
                if direction == "up" and pos > 0:
                    a, b = idxs[pos], idxs[pos - 1]
                    deck["slides"][a], deck["slides"][b] = deck["slides"][b], deck["slides"][a]
                elif direction == "down" and pos < len(idxs) - 1:
                    a, b = idxs[pos], idxs[pos + 1]
                    deck["slides"][a], deck["slides"][b] = deck["slides"][b], deck["slides"][a]
                save_deck(deck)
                self._json({"deck": deck})
                return

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/theme", path)
            if m:
                deck = load_deck(m.group(1))
                body = self._read_json()
                if isinstance(body.get("theme"), dict):
                    engine.apply_theme(deck, theme_obj=body["theme"])
                else:
                    engine.apply_theme(deck, theme_id=str(body.get("theme_id", "white")))
                save_deck(deck)
                self._json({"deck": deck})
                return

            if path == "/api/templates/from-prompt":
                body = self._read_json()
                theme = engine.theme_from_prompt(str(body.get("prompt", "")))
                self._json({"theme": theme})
                return

            self._error(404, "not found")
        except FileNotFoundError:
            self._error(404, "deck not found")
        except Exception as exc:
            traceback.print_exc()
            self._error(500, str(exc))

    # ---------- PUT ----------
    def do_PUT(self):
        try:
            path = urlparse(self.path).path

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/slides/([A-Za-z0-9_-]+)", path)
            if m:
                deck = load_deck(m.group(1))
                slide = find_slide(deck, m.group(2))
                if not slide:
                    self._error(404, "slide not found")
                    return
                body = self._read_json()
                incoming = body.get("slide")
                if not isinstance(incoming, dict):
                    self._error(400, "缺少 slide")
                    return
                layout = incoming.get("layout") if incoming.get("layout") in engine.LAYOUTS else slide["layout"]
                slide["title"] = str(incoming.get("title", slide.get("title", "")))[:80]
                slide["layout"] = layout
                slide["content"] = engine.normalize_content(layout, incoming.get("content"))
                slide["notes"] = str(incoming.get("notes", slide.get("notes", "")))[:400]
                slide["status"] = "ready" if engine.slide_has_content(slide) else "empty"
                slide["updated_at"] = engine.now()
                save_deck(deck)
                self._json({"deck": deck, "slide": slide})
                return

            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)", path)
            if m:
                old = load_deck(m.group(1))
                body = self._read_json()
                incoming = body.get("deck")
                if not isinstance(incoming, dict) or incoming.get("id") != old.get("id"):
                    self._error(400, "deck 数据不匹配")
                    return
                deck = normalize_deck_payload(incoming)
                deck["updated_at"] = engine.now()
                save_deck(deck)
                self._json({"deck": deck})
                return

            self._error(404, "not found")
        except FileNotFoundError:
            self._error(404, "deck not found")
        except Exception as exc:
            traceback.print_exc()
            self._error(500, str(exc))

    # ---------- DELETE ----------
    def do_DELETE(self):
        try:
            path = urlparse(self.path).path
            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/slides/([A-Za-z0-9_-]+)", path)
            if m:
                deck = load_deck(m.group(1))
                before = len(deck["slides"])
                deck["slides"] = [s for s in deck["slides"] if s.get("id") != m.group(2)]
                if len(deck["slides"]) == before:
                    self._error(404, "slide not found")
                    return
                save_deck(deck)
                self._json({"deck": deck})
                return
            self._error(404, "not found")
        except FileNotFoundError:
            self._error(404, "deck not found")
        except Exception as exc:
            traceback.print_exc()
            self._error(500, str(exc))

    # ---------- PATCH ----------
    def do_PATCH(self):
        try:
            path = urlparse(self.path).path
            m = re.fullmatch(r"/api/decks/([A-Za-z0-9_-]+)/meta", path)
            if m:
                deck = load_deck(m.group(1))
                body = self._read_json()
                if "title" in body:
                    deck["title"] = str(body["title"])[:80]
                if "subtitle" in body:
                    deck["subtitle"] = str(body["subtitle"])[:120]
                if body.get("theme"):
                    engine.apply_theme(deck, theme_id=str(body["theme"]))
                save_deck(deck)
                self._json({"deck": deck})
                return
            self._error(404, "not found")
        except FileNotFoundError:
            self._error(404, "deck not found")
        except Exception as exc:
            traceback.print_exc()
            self._error(500, str(exc))

    # ---------- SSE generation ----------
    def _handle_generate(self, deck_id: str):
        body = self._read_json()
        target = str(body.get("target", "all"))
        deck = load_deck(deck_id)
        slides = select_slides(deck, target)
        if not slides:
            self._sse_start()
            self._sse("done", {"generated": 0, "total": 0,
                               "message": "没有待生成的页面"})
            return

        self._sse_start()
        self._sse("start", {"total": len(slides), "target": target})
        generated = 0
        for i, slide in enumerate(slides):
            self._sse("progress", {
                "index": i + 1, "total": len(slides),
                "slide_id": slide.get("id"), "title": slide.get("title"),
            })
            try:
                result = engine.generate_slide(deck, slide)
            except Exception as exc:
                print(f"[generate] {exc}", file=sys.stderr)
                self._sse("error", {"message": str(exc), "slide_id": slide.get("id")})
                continue
            with _LOCK:
                current = load_deck(deck_id)
                item = find_slide(current, slide["id"])
                if item is not None:
                    item.update(result["slide"])
                    current["updated_at"] = engine.now()
                    save_deck(current)
                else:
                    current = deck
            generated += 1
            self._sse("slide", {
                "slide": result["slide"],
                "mode": result.get("mode", "llm"),
                "done": generated,
                "total": len(slides),
            })
        self._sse("done", {"generated": generated, "total": len(slides)})


def seed_demo():
    """A fresh checkout starts with one editable demo deck."""
    if any(DECKS_DIR.glob("*.json")):
        return
    seed = WEB_DIR / "demo-ai.json"
    if seed.exists():
        shutil.copyfile(seed, DECKS_DIR / "demo-ai.json")


def main():
    host = os.getenv("DECK_HOST", "127.0.0.1")
    port = int(os.getenv("DECK_PORT", "7861"))
    seed_demo()
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    print(f"MajorAgent Studio running at http://{host}:{port}")
    print(f"mock={engine.is_mock()} llm_key={engine.has_api_key()}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
