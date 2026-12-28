# MajorAgent Studio · 分级生成与编辑 Web UI

这是现有 MajorAgent 的一个**独立 Web 原型**，不替换原来的 Gradio 应用。它把“整份一次性生成”改成了：

1. **先出大框架**：只生成章节与页面标题，正文留空；
2. **再部分生成**：按节生成、按页生成，生成过程通过 SSE 实时推送到页面；
3. **随时手动改**：画布上双击文字直接改，右侧改标题/版式/备注；
4. **一句话改选中页**：对话面板里输入“改成左右两栏”“加一条案例”等指令；
5. **样板生成与切换**：内置 6 套样板，也可用一句风格描述生成自定义配色；
6. **导出**：把当前 deck 导出为独立的 Reveal.js HTML，或导出为可编辑的 PowerPoint（`.pptx`）。

## 运行

核心 Studio 只依赖 Python 标准库（LLM 调用使用 `urllib`），无需安装 FastAPI / Gradio；**PPTX 导出额外需要 `python-pptx`**：

```powershell
# 首次启用 PPTX 导出时安装一次（若当前 Python 还没有）
python -m pip install python-pptx
# 或使用项目里的依赖清单
python -m pip install -r requirements-pptx.txt

# 默认：调用 .env 里的 DeepSeek
python src/webapp.py

# 或者用启动脚本（会自动寻找可用的 Python）
.\run_webui.ps1

# 若 PowerShell 拦截脚本执行：
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_webui.ps1

# 离线演示：完全不调用 LLM，用内置兜底内容
$env:DECK_MOCK="1"
.\run_webui.ps1
```

打开：

```text
http://127.0.0.1:7861
```

可用环境变量：

| 变量 | 默认 | 说明 |
|---|---|---|
| `DECK_HOST` | `127.0.0.1` | 监听地址 |
| `DECK_PORT` | `7861` | 端口 |
| `DECK_MOCK` | `0` | `1` 时强制离线兜底，便于演示/答辩 |

> 如果 `python` 不在 PATH，可使用项目原有的 Python 解释器。没有安装 `python-pptx` 时，除 PPTX 导出外的功能仍可正常使用；点击“导出 PPTX”会提示安装依赖。

## 使用流程

1. 点“新建”，输入主题，选择章节数与初始样板；
2. 等待“大框架”生成：左侧出现章节与页面，页面状态为空白；
3. 点某个章节的“本节”、某一页的“生成”，或顶部“生成全部”；
4. 生成过程中：页面逐页出现，状态点变绿；可随时点开已完成页；
5. 修改：
   - 画布双击文字直接改，失焦自动保存；
   - 右侧“内容”改标题、版式、备注；
   - 右侧“对话”对选中页说一句话；
6. 右侧“样板”切全局主题，或输入风格描述生成自定义样板；
7. 顶部“导出 HTML”下载可直接演示的文件；“导出 PPTX”下载可在 PowerPoint / WPS 中继续编辑的 `.pptx`。

## 数据与文件

- 每份 deck 存在 `decks/<id>.json`，是纯 JSON，方便调试与备份。
- 内置演示 deck：`src/webui/demo-ai.json`；首次启动且 `decks/` 为空时会自动复制到 `decks/demo-ai.json`，页面默认加载最近修改的一份。
- 导出的 HTML 使用 Reveal.js CDN；离线演示时若没有网络，翻页脚本可能不可用，但页面内容仍可查看。

## API 一览

| 方法 | 路径 | 作用 |
|---|---|---|
| `POST` | `/api/decks` | 生成大框架并创建 deck |
| `GET` | `/api/decks/{id}` | 读取 deck |
| `POST` | `/api/decks/{id}/generate` | SSE：`all` / `section:<id>` / `slide:<id>` |
| `PUT` | `/api/decks/{id}/slides/{sid}` | 保存整页内容（直接编辑） |
| `POST` | `/api/decks/{id}/slides/{sid}/layout` | 切换版式并迁移已有文本 |
| `POST` | `/api/decks/{id}/slides/{sid}/nl-edit` | 自然语言修改选中页 |
| `POST` | `/api/decks/{id}/slides/{sid}/move` | 上移/下移 |
| `POST` | `/api/decks/{id}/sections` | 新增章节 |
| `POST` | `/api/decks/{id}/slides` | 新增空白页 |
| `POST` | `/api/decks/{id}/theme` | 应用内置或自定义样板 |
| `GET` | `/api/templates` | 内置样板列表 |
| `POST` | `/api/templates/from-prompt` | 从风格描述生成样板 |
| `GET` | `/api/templates/{id}/sample` | 3 页样板预览 |
| `GET` | `/api/decks/{id}/export` | 导出 Reveal.js HTML |
| `GET` | `/api/decks/{id}/export.pptx` | 导出可编辑 PowerPoint（依赖 `python-pptx`） |

## 当前边界

- 本版支持 **HTML 与 PPTX 导出**；PPTX 导出会按当前 9 种版式写入原生文本、形状和表格，图文版式目前仍输出配图占位框；PDF 导出未做；
- 本版不做参考图上传/视觉模型归纳，样板以“内置 + 文本描述”为主；
- 生成是**逐页顺序**执行，保证进度可见；后续可加页级并发与断点恢复；
- 没有登录与多用户隔离，定位是本地单用户原型。

## 与开题方案的关系

这一版对应开题方案中的 P0 主链路：

- 大框架生成 = 分级生成；
- 本节/本页/全部 = 部分生成与实时生成；
- 画布直接编辑 = 直接操作通道；
- 对话面板 = 自然语言通道；
- 样板面板 = 样板生成；
- JSON deck = Slide IR 的最小可用版本。

下一步优先补：PDF 导出、参考图样板归纳、页级并发、版本历史与断点恢复。
