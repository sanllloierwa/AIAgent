# agent.py
import re
import json
import sys
import queue
import threading
import webbrowser
from datetime import datetime
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, DEEPSEEK_REASONING_EFFORT, OPENAI_DEFAULT_HEADERS, MAX_AGENT_ROUNDS

deepseek_client = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL,
    default_headers=OPENAI_DEFAULT_HEADERS
)

REACT_PROMPT = """你是一个智能助手，擅长生成PPT和讲义。当前用户偏好如下：
{preferences}

你可以使用以下工具：
- generate_ppt: 【联网研究+自动配图】生成完整详细的PPT。输入：用户的原始需求描述。工具内部自动完成"联网搜索→资料整理→大纲生成→搜索配图→逐节展开→合并"全流程。生成的PPT基于真实网络资料，数据可靠。
- generate_handout: 根据纲要生成讲义的HTML代码。输入：文本纲要。
- web_search: 联网搜索资料，输入为搜索关键词（字符串），返回标题、URL、摘要列表（JSON格式）。
- web_fetch: 抓取指定网页的正文内容，输入为URL（字符串），返回提取的文本。
- search_image: 根据关键词搜索并下载图片到本地，输入为关键词（字符串）。
- get_preferences: 查看当前偏好设置，无需输入。
- set_preference: 修改偏好，输入格式 'key=value'。可用键：ppt_theme, font_size, include_toc, handout_detail, enable_web_research, image_source（auto=自动搜图, user=仅用user_images/中的图, both=两者都用）。

工作流程建议：
1. 如果用户要求生成PPT，直接将用户的完整需求传给 generate_ppt 工具，联网研究和配图全自动完成。
2. 如果需要更深入研究，先用 web_search 搜索，再用 web_fetch 抓取重点页面，然后将收集的资料合并后传给 generate_ppt。
3. 生成完成后，向用户简要说明结果。

请严格遵循以下格式：

Question: 用户的问题
Thought: 你的思考
Action: 工具名称
Action Input: 工具的输入（字符串）
Observation: 工具返回的结果
...（可重复）
Thought: 我现在知道最终答案了
Final Answer: 对用户的最终回复

开始！

Question: {question}
{history}
Thought:
"""


def save_html_file(html_code: str, username: str, open_browser: bool = True) -> str:
    """保存 HTML 代码到 .html 文件，open_browser=True 时自动在浏览器中打开"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    html_filename = f"{username}_output_{timestamp}.html"
    with open(html_filename, "w", encoding='utf-8') as f:
        f.write(html_code)
    _emit(f"📄 HTML 文件已保存至 {html_filename}")

    if open_browser:
        try:
            webbrowser.open(html_filename)
            _emit("🖥️  已在浏览器中打开，使用方向键/空格翻页。")
        except Exception as e:
            _emit(f"⚠️ 自动打开浏览器失败: {e}，请手动打开该文件。")
    return html_filename


# 进度输出钩子：默认打印到控制台；run_agent_stream 运行时替换为事件回调
_progress_hook = print

# 所有对真实控制台的写入都经此锁串行化（TextIOWrapper 非线程安全）
_STDOUT_LOCK = threading.Lock()


def _emit(msg):
    _progress_hook(msg)


def _agent_worker(username, user_info, tools, update_prefs_callback, question, event_queue, echo=False):
    """在独立线程中运行 ReAct 循环，所有事件推入 event_queue"""
    global _progress_hook

    def progress(msg):
        event_queue.put({"type": "log", "content": msg})
        if echo:
            with _STDOUT_LOCK:
                try:
                    print(msg)
                except Exception:
                    pass

    # 安装进度钩子：把 tools/research/images 的进度输出转发为事件（结束后还原）
    import importlib
    hooked = []
    for name in ("tools", "research", "images"):
        try:
            mod = importlib.import_module(name)
        except ImportError:
            continue
        hooked.append((mod, getattr(mod, "_progress_hook", print)))
        mod._progress_hook = progress
    old_agent_hook = _progress_hook
    _progress_hook = progress

    try:
        prefs = user_info["preferences"]
        tool_funcs = {
            "generate_ppt": tools.generate_ppt,
            "generate_handout": tools.generate_handout,
            "get_preferences": tools.get_preferences,
            "set_preference": tools.set_preference,
            "search_image": tools.search_image,
            "web_search": tools.web_search,
            "web_fetch": tools.web_fetch,
        }

        history = ""

        for _ in range(MAX_AGENT_ROUNDS):
            prompt = REACT_PROMPT.format(
                preferences=json.dumps(prefs, indent=2),
                question=question,
                history=history
            )
            event_queue.put({"type": "log", "content": "🤔 正在调用大模型推理..."})
            try:
                response = deepseek_client.chat.completions.create(
                    model=DEEPSEEK_MODEL,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0,
                    reasoning_effort=DEEPSEEK_REASONING_EFFORT,
                    extra_body={"thinking": {"type": "enabled"}}
                )
                llm_output = response.choices[0].message.content or ""
            except Exception as e:
                event_queue.put({"type": "done", "final": "", "error": f"LLM 调用失败: {e}"})
                return
            event_queue.put({"type": "agent", "content": llm_output})

            # 解析 Action
            action_match = re.search(r"Action:\s*(\w+)", llm_output)
            input_match = re.search(r"Action Input:\s*(.+)", llm_output)
            tool_name = "unknown"
            tool_input = ""

            if action_match and input_match:
                tool_name = action_match.group(1)
                tool_input = input_match.group(1).strip().strip('"')
                if tool_name in tool_funcs:
                    event_queue.put({"type": "log", "content": f"🔧 调用工具：{tool_name}"})
                    try:
                        observation = tool_funcs[tool_name](tool_input)
                    except Exception as e:
                        observation = f"工具执行出错: {e}"
                    # 如果工具返回了完整 HTML 文档，立即保存
                    if isinstance(observation, str) and observation.strip().lower().startswith(("<!doctype html", "<html")):
                        filename = save_html_file(observation, username, open_browser=False)
                        event_queue.put({"type": "html", "code": observation, "path": filename})
                        obs_lines = observation.count('\n')
                        observation = f"[HTML文档已生成并保存，共{obs_lines}行]"
                    elif isinstance(observation, str):
                        if len(observation) > 500:
                            observation = observation[:500] + "..."
                    else:
                        observation = str(observation)
                else:
                    observation = f"错误：未知工具 {tool_name}"
            else:
                observation = "格式错误，请输出正确的 Action 和 Action Input"

            history += f"Thought: {llm_output.split('Thought:')[-1].split('Action:')[0]}\n"
            history += f"Action: {tool_name}\nAction Input: {tool_input}\nObservation: {observation}\n"

            if tool_name == "set_preference" and "偏好已更新" in observation:
                update_prefs_callback(username, tools.prefs)

            # Final Answer 处理（放在 Action 之后，确保本轮工具已执行）
            if "Final Answer:" in llm_output:
                final = llm_output.split("Final Answer:")[-1].strip()
                # 只在工具还没保存过文件时，才从 Final Answer 中提取 HTML
                code_match = re.search(r"```html\n(.*?)\n```", final, re.DOTALL)
                if code_match and not (action_match and input_match and tool_name == "generate_ppt"):
                    html_code = code_match.group(1)
                    filename = save_html_file(html_code, username, open_browser=False)
                    event_queue.put({"type": "html", "code": html_code, "path": filename})
                    final = final.replace(code_match.group(0), f"[HTML文档已生成并保存至 {filename}]")
                event_queue.put({"type": "done", "final": final, "error": None})
                return

        event_queue.put({"type": "done", "final": "", "error": None})
    finally:
        for mod, old in hooked:
            mod._progress_hook = old
        _progress_hook = old_agent_hook


def run_agent_stream(username, user_info, tools, update_prefs_callback, question, echo=False):
    """流式执行一轮 ReAct 对话，逐事件 yield：
    - {"type": "log", "content": str}        工具/流程进度行
    - {"type": "agent", "content": str}      大模型本轮原始输出（Thought/Action/Final Answer）
    - {"type": "html", "code": str, "path": str}  生成的完整 HTML 文档（已保存到本地）
    - {"type": "done", "final": str, "error": str|None}  本轮结束
    - {"type": "heartbeat"}                  无事件时的保活信号
    echo=True 时进度同时回显到控制台（UI 调试用；CLI 由调用方负责打印）
    """
    event_queue = queue.Queue()
    worker = threading.Thread(
        target=_agent_worker,
        args=(username, user_info, tools, update_prefs_callback, question, event_queue, echo),
        daemon=True,
    )
    worker.start()

    while True:
        try:
            event = event_queue.get(timeout=0.2)
        except queue.Empty:
            if not worker.is_alive():
                break
            yield {"type": "heartbeat"}
            continue
        yield event
        if event.get("type") == "done":
            break

    while True:  # 排空残余事件
        try:
            yield event_queue.get_nowait()
        except queue.Empty:
            break
    worker.join()


def run_agent(username: str, user_info: dict, tools, update_prefs_callback, first_question: str = None):
    """CLI 版入口：复用 run_agent_stream，保持原有交互体验"""
    prefs = user_info["preferences"]
    print(f"\n欢迎 {username}！当前偏好：{prefs}\n")
    question = first_question or input("请输入您的需求：")

    for event in run_agent_stream(username, user_info, tools, update_prefs_callback, question):
        etype = event.get("type")
        with _STDOUT_LOCK:
            if etype == "log":
                print(event["content"])
            elif etype == "agent":
                print(f"\n🤖 Agent: {event['content']}\n")
            elif etype == "html":
                try:
                    webbrowser.open(event["path"])
                    print(f"🖥️  已在浏览器中打开 {event['path']}，使用方向键/空格翻页。")
                except Exception as e:
                    print(f"⚠️ 自动打开浏览器失败: {e}，请手动打开该文件。")
            elif etype == "done":
                if event.get("error"):
                    print(f"❌ {event['error']}")
                elif event.get("final"):
                    print(event["final"])
                print("✅ 最终结果已输出。")

    # 询问是否继续
    again = input("\n是否继续其他操作？(y/n): ")
    if again.lower() == 'y':
        run_agent(username, user_info, tools, update_prefs_callback)
