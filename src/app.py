# app.py - MajorAgent 的 Gradio 网页 UI
import os
import sys
import html as html_lib

# 统一以项目根目录为工作目录（users.json / user_images / 输出 HTML 均使用相对路径）
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PROJECT_ROOT)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

# Windows 重定向输出时默认用 GBK，emoji 进度行会触发 UnicodeEncodeError
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import gradio as gr
from user_manager import register, login, update_preferences
from tools import AgentTools, REVEAL_THEME_MAP, FONT_SIZE_MAP
from agent import run_agent_stream

THEME_CHOICES = list(REVEAL_THEME_MAP.keys())
FONT_CHOICES = list(FONT_SIZE_MAP.keys())
DETAIL_CHOICES = ["brief", "medium", "full"]
IMAGE_SOURCE_CHOICES = ["auto", "user", "both"]

DEFAULT_PREFS = {
    "ppt_theme": "default",
    "font_size": "11pt",
    "include_toc": True,
    "handout_detail": "medium",
    "enable_web_research": True,
    "image_source": "both",
}

PLACEHOLDER_PREVIEW = "<p style='color:#888;text-align:center;padding:80px 0;'>生成 PPT 或讲义后将在此处预览<br>（在预览框内点击后可用方向键 / 空格翻页）</p>"
PLACEHOLDER_WELCOME = "### 👋 欢迎使用 MajorAgent"


def make_preview_html(doc: str) -> str:
    """把完整 HTML 文档放入 iframe srcdoc 中内嵌预览"""
    escaped = html_lib.escape(doc, quote=True)
    return (
        '<iframe srcdoc="' + escaped + '" '
        'style="width:100%;height:560px;border:1px solid #ccc;border-radius:8px;background:#fff;"></iframe>'
    )


# ---------- 登录 / 注册 ----------
# 返回值按输出组件顺序：user_state, login_page, chat_page, status, theme_dd, font_dd,
# toc_cb, detail_dd, research_cb, source_dd, welcome_md, chatbot, preview_html, file_dl
def handle_register(username, password):
    if not username.strip() or not password:
        return "⚠️ 请输入用户名和密码"
    if register(username.strip(), password):
        return f"✅ 注册成功！用户「{username.strip()}」已创建，请切换到登录页登录。"
    return "⚠️ 用户名已存在"


def handle_login(username, password):
    if not username.strip() or not password:
        return (None, gr.skip(), gr.skip(), "⚠️ 请输入用户名和密码") + (gr.skip(),) * 10
    user = login(username.strip(), password)
    if not user:
        return (None, gr.skip(), gr.skip(), "⚠️ 登录失败：用户名或密码错误") + (gr.skip(),) * 10
    prefs = {**DEFAULT_PREFS, **user.get("preferences", {})}
    user["preferences"] = prefs
    return (
        {"username": username.strip(), "user": user},
        gr.update(visible=False),          # login_page
        gr.update(visible=True),           # chat_page
        "",                                # status
        prefs["ppt_theme"],
        prefs["font_size"],
        prefs["include_toc"],
        prefs["handout_detail"],
        prefs["enable_web_research"],
        prefs["image_source"],
        f"### 👋 欢迎，{username.strip()}",
        [],                                # chatbot 清空
        PLACEHOLDER_PREVIEW,               # 预览重置
        None,                              # 下载重置
    )


def handle_logout():
    # 返回值按输出组件顺序：user_state, login_page, chat_page, status, chatbot, preview_html, file_dl, welcome_md
    return (
        None,
        gr.update(visible=True),
        gr.update(visible=False),
        "已退出登录",
        [],
        PLACEHOLDER_PREVIEW,
        None,
        PLACEHOLDER_WELCOME,
    )


# ---------- 偏好设置 ----------
def handle_save_prefs(user_state, ppt_theme, font_size, include_toc, handout_detail,
                      enable_web_research, image_source):
    if not user_state:
        return gr.skip(), "⚠️ 请先登录"
    prefs = {
        "ppt_theme": ppt_theme,
        "font_size": font_size,
        "include_toc": bool(include_toc),
        "handout_detail": handout_detail,
        "enable_web_research": bool(enable_web_research),
        "image_source": image_source,
    }
    update_preferences(user_state["username"], prefs)
    user_state["user"]["preferences"].update(prefs)
    return user_state, f"✅ 偏好已保存：{prefs}"


# ---------- 对话 ----------
def chat_respond(message, history, user_state):
    """生成器：逐事件流式更新聊天区，生成 HTML 后更新预览与下载
    返回值按输出组件顺序：chatbot, preview_html, file_dl, status"""
    if not user_state:
        yield history + [{"role": "assistant", "content": "❌ 请先登录"}], gr.skip(), gr.skip(), ""
        return
    if not message or not message.strip():
        yield history, gr.skip(), gr.skip(), ""
        return

    username = user_state["username"]
    prefs = dict(user_state["user"].get("preferences", {}))
    tools = AgentTools(prefs)

    history = history + [{"role": "user", "content": message.strip()}]
    assistant_msg = {"role": "assistant", "content": ""}
    history = history + [assistant_msg]

    buf = []
    pending_html = None
    pending_file = None

    try:
        for event in run_agent_stream(username, user_state["user"], tools, update_preferences,
                                      message.strip(), echo=True):
            et = event.get("type")
            if et == "heartbeat":
                continue
            elif et == "log":
                buf.append(event["content"])
            elif et == "agent":
                text = (event.get("content") or "").strip()
                buf.append("**🤖 Agent 输出**\n\n" + (text or "（模型返回空内容）"))
            elif et == "html":
                pending_html = event["code"]
                pending_file = event["path"]
                buf.append(f"📄 已生成 HTML 文档：`{os.path.basename(pending_file)}`")
            elif et == "done":
                if event.get("error"):
                    buf.append(f"❌ {event['error']}")
                elif event.get("final"):
                    buf.append("**✅ 最终回答**\n\n" + event["final"])

            assistant_msg["content"] = "\n\n".join(buf)

            preview_val = make_preview_html(pending_html) if pending_html is not None else gr.skip()
            file_val = pending_file if pending_file is not None else gr.skip()
            pending_html = None
            pending_file = None
            yield history, preview_val, file_val, ""
    except Exception as e:
        assistant_msg["content"] = "\n\n".join(buf) + f"\n\n❌ 处理出错：{e}"
        yield history, gr.skip(), gr.skip(), ""


# ---------- 界面 ----------
with gr.Blocks(title="MajorAgent · AI 自动生成 PPT", theme=gr.themes.Soft()) as demo:
    user_state = gr.State(None)

    # 登录 / 注册页
    with gr.Column(visible=True) as login_page:
        gr.Markdown("# 🎓 MajorAgent\n### AI 智能体 · 自动生成 PPT 与讲义")
        with gr.Tabs():
            with gr.Tab("登录"):
                login_username = gr.Textbox(label="用户名")
                login_password = gr.Textbox(label="密码", type="password")
                login_btn = gr.Button("登 录", variant="primary")
            with gr.Tab("注册"):
                reg_username = gr.Textbox(label="用户名")
                reg_password = gr.Textbox(label="密码", type="password")
                reg_btn = gr.Button("注 册", variant="primary")
        status = gr.Markdown("")

    # 聊天页
    with gr.Column(visible=False) as chat_page:
        with gr.Row():
            welcome_md = gr.Markdown(PLACEHOLDER_WELCOME)
            logout_btn = gr.Button("退出登录", size="sm")

        with gr.Row():
            with gr.Column(scale=3):
                chatbot = gr.Chatbot(type="messages", height=460, label="对话")
                with gr.Row():
                    msg_box = gr.Textbox(label="输入需求",
                                         placeholder="例如：帮我生成一份关于人工智能发展史的PPT，5节",
                                         scale=5)
                    send_btn = gr.Button("发送", variant="primary", scale=1)
                gr.Examples(
                    examples=[
                        "帮我生成一份介绍图灵测试的PPT，3节即可",
                        "搜索人工智能领域的最新进展",
                        "生成一份关于Python编程基础的讲义",
                    ],
                    inputs=msg_box,
                )
            with gr.Column(scale=2):
                preview_html = gr.HTML(PLACEHOLDER_PREVIEW,
                                       label="PPT 预览（生成后可在框内用方向键翻页）")
                file_dl = gr.File(label="下载生成的文件")
                with gr.Accordion("偏好设置", open=False):
                    theme_dd = gr.Dropdown(THEME_CHOICES, value="default", label="PPT 主题")
                    font_dd = gr.Dropdown(FONT_CHOICES, value="11pt", label="字号")
                    toc_cb = gr.Checkbox(True, label="包含目录页")
                    research_cb = gr.Checkbox(True, label="联网研究（搜真实资料）")
                    source_dd = gr.Dropdown(IMAGE_SOURCE_CHOICES, value="both",
                                            label="图片来源（auto=自动搜图 / user=仅用户图 / both=两者）")
                    detail_dd = gr.Dropdown(DETAIL_CHOICES, value="medium", label="讲义详细程度")
                    save_prefs_btn = gr.Button("保存偏好", variant="secondary")

    # 事件绑定
    reg_btn.click(handle_register, [reg_username, reg_password], status)
    login_btn.click(
        handle_login, [login_username, login_password],
        [user_state, login_page, chat_page, status, theme_dd, font_dd, toc_cb,
         detail_dd, research_cb, source_dd, welcome_md, chatbot, preview_html, file_dl],
    )
    logout_btn.click(
        handle_logout, None,
        [user_state, login_page, chat_page, status, chatbot, preview_html, file_dl, welcome_md],
    )
    chat_args = dict(
        fn=chat_respond,
        inputs=[msg_box, chatbot, user_state],
        outputs=[chatbot, preview_html, file_dl, status],
        concurrency_limit=1,
    )
    send_btn.click(**chat_args).then(lambda: "", None, msg_box)
    msg_box.submit(**chat_args).then(lambda: "", None, msg_box)
    save_prefs_btn.click(
        handle_save_prefs,
        [user_state, theme_dd, font_dd, toc_cb, detail_dd, research_cb, source_dd],
        [user_state, status],
    )


if __name__ == "__main__":
    demo.queue(default_concurrency_limit=1)
    demo.launch(server_name="127.0.0.1", server_port=7860, inbrowser=True)
